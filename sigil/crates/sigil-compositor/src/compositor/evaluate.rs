//! Drawing a node: each kind of node evaluated to a texture the size of
//! what is being composed, and a layer drawn over what lies beneath it.

use kurbo::Affine;
use sigil_core::{Color, Error, Result};

use super::pipeline::Mode;
use super::pool::{Target, Value, owned};
use super::{Compositor, Scope};
use crate::shader::pack;
use crate::{FORMAT, Layer, Node, Uniform};

/// Draws a layer: reads `input0` through the inverse of the layer's
/// placement, fades it, and feathers the one pixel at its edge so a layer
/// that was moved or turned has no stair-stepped border. A layer laid edge
/// to edge reads every pixel at its centre and is copied exactly.
const BLIT: &str = "
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * frame.resolution;
    let origin = vec2<f32>(
        dot(params.across.xy, at) + params.across.z,
        dot(params.down.xy, at) + params.down.z,
    );
    let inside = min(origin, frame.resolution - origin) + vec2<f32>(0.5);
    let coverage = clamp(inside.x, 0.0, 1.0) * clamp(inside.y, 0.0, 1.0);
    return sample(input0, origin / frame.resolution) * (params.opacity * coverage);
}
";

/// One direction of a separable Gaussian. The kernel reaches three standard
/// deviations; beyond 64 taps a side the taps spread apart instead of
/// multiplying, and the sampler's filtering covers the gaps.
const BLUR: &str = "
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let sigma = max(params.sigma, 0.001);
    let reach = ceil(sigma * 3.0);
    let taps = min(reach, 64.0);
    let stride = reach / max(taps, 1.0);
    let step = params.direction / frame.resolution;
    var total = vec4<f32>(0.0);
    var weight = 0.0;
    for (var tap = -i32(taps); tap <= i32(taps); tap++) {
        let distance = f32(tap) * stride;
        let w = exp(-0.5 * distance * distance / (sigma * sigma));
        total += sample(input0, uv + step * distance) * w;
        weight += w;
    }
    return total / weight;
}
";

impl Compositor {
    pub(super) fn evaluate(
        &mut self,
        node: &Node,
        scope: &Scope<'_>,
        encoder: &mut wgpu::CommandEncoder,
    ) -> Result<Value> {
        match node {
            Node::Source(name) => {
                let view = scope.sources.get(name).ok_or_else(|| {
                    Error::new(format!(
                        "the composition reads a source named '{name}' and the frame supplies \
                         none by that name"
                    ))
                })?;
                Ok(Value {
                    view: view.clone(),
                    owned: None,
                })
            }
            Node::Solid(color) => {
                let target = self.take(scope.size)?;
                clear(encoder, &target.view, *color);
                Ok(owned(target))
            }
            Node::Stack(layers) => {
                // Every layer is evaluated before the first is drawn, so a
                // layer that cannot be evaluated leaves nothing half drawn.
                let mut values = Vec::with_capacity(layers.len());
                for layer in layers {
                    match self.evaluate(&layer.node, scope, encoder) {
                        Ok(value) => values.push(value),
                        Err(problem) => {
                            values.into_iter().for_each(|value| self.release(value));
                            return Err(problem);
                        }
                    }
                }
                let target = self.take(scope.size)?;
                clear(encoder, &target.view, Color::TRANSPARENT);
                for (layer, value) in layers.iter().zip(values) {
                    let drawn = self.blit(
                        layer,
                        &value.view,
                        &target.view,
                        Mode::Over(layer.blend),
                        FORMAT,
                        scope,
                        encoder,
                    );
                    self.release(value);
                    drawn?;
                }
                Ok(owned(target))
            }
            Node::Shader(shader) => {
                let pipeline = self.pipeline(
                    &shader.wgsl,
                    shader.inputs.len(),
                    &shader.uniforms,
                    Mode::Replace,
                    FORMAT,
                )?;
                let mut values = Vec::with_capacity(shader.inputs.len());
                for input in &shader.inputs {
                    match self.evaluate(input, scope, encoder) {
                        Ok(value) => values.push(value),
                        Err(problem) => {
                            values.into_iter().for_each(|value| self.release(value));
                            return Err(problem);
                        }
                    }
                }
                let target = self.take(scope.size)?;
                let views: Vec<&wgpu::TextureView> = values.iter().map(|value| &value.view).collect();
                self.run(&pipeline, &target.view, scope, &pack(&shader.uniforms), &views, encoder);
                values.into_iter().for_each(|value| self.release(value));
                Ok(owned(target))
            }
            Node::Blur { input, sigma } => {
                let value = self.evaluate(input, scope, encoder)?;
                if *sigma <= 0.0 {
                    return Ok(value);
                }
                // A blur's reach is in units, and the pass counts pixels.
                let sigma = *sigma * scope.scale as f32;
                let across = self.blur(&value.view, [1.0, 0.0], sigma, scope, encoder);
                self.release(value);
                let across = across?;
                let down = self.blur(&across.view, [0.0, 1.0], sigma, scope, encoder);
                self.give_back(across);
                Ok(owned(down?))
            }
            Node::Previous => match self.previous.get(scope.history) {
                Some(before) if before.target.size == scope.size => Ok(Value {
                    view: before.target.view.clone(),
                    owned: None,
                }),
                _ => {
                    let target = self.take(scope.size)?;
                    clear(encoder, &target.view, Color::TRANSPARENT);
                    Ok(owned(target))
                }
            },
        }
    }

    fn blur(
        &mut self,
        input: &wgpu::TextureView,
        direction: [f32; 2],
        sigma: f32,
        scope: &Scope<'_>,
        encoder: &mut wgpu::CommandEncoder,
    ) -> Result<Target> {
        let uniforms = [
            ("direction".to_owned(), Uniform::Vec2(direction)),
            ("sigma".to_owned(), Uniform::Float(sigma)),
        ];
        let pipeline = self.pipeline(BLUR, 1, &uniforms, Mode::Replace, FORMAT)?;
        let target = self.take(scope.size)?;
        self.run(&pipeline, &target.view, scope, &pack(&uniforms), &[input], encoder);
        Ok(target)
    }

    #[allow(clippy::too_many_arguments)]
    pub(super) fn blit(
        &mut self,
        layer: &Layer,
        input: &wgpu::TextureView,
        target: &wgpu::TextureView,
        mode: Mode,
        format: wgpu::TextureFormat,
        scope: &Scope<'_>,
        encoder: &mut wgpu::CommandEncoder,
    ) -> Result<()> {
        // The shader walks the target's pixels and asks where in the layer
        // each came from, which is the placement run backwards. A placement
        // that flattens the layer to nothing has no way back and draws
        // nothing.
        let placement = if layer.transform == Affine::IDENTITY {
            Affine::IDENTITY
        } else if layer.transform.determinant().abs() < 1e-12 {
            return Ok(());
        } else {
            // A placement is in units and the pass walks pixels, so what
            // it moves by is carried into pixels.
            let [a, b, c, d, e, f] = layer.transform.as_coeffs();
            Affine::new([a, b, c, d, e * scope.scale, f * scope.scale]).inverse()
        };
        let [a, b, c, d, e, f] = placement.as_coeffs().map(|value| value as f32);
        let uniforms = [
            ("across".to_owned(), Uniform::Vec3([a, c, e])),
            ("down".to_owned(), Uniform::Vec3([b, d, f])),
            ("opacity".to_owned(), Uniform::Float(layer.opacity.clamp(0.0, 1.0))),
        ];
        let pipeline = self.pipeline(BLIT, 1, &uniforms, mode, format)?;
        self.run(&pipeline, target, scope, &pack(&uniforms), &[input], encoder);
        Ok(())
    }
}

/// Fills `view` with one colour.
fn clear(encoder: &mut wgpu::CommandEncoder, view: &wgpu::TextureView, color: Color) {
    let alpha = f64::from(color.a);
    encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
        label: Some("sigil clear"),
        color_attachments: &[Some(wgpu::RenderPassColorAttachment {
            view,
            depth_slice: None,
            resolve_target: None,
            ops: wgpu::Operations {
                load: wgpu::LoadOp::Clear(wgpu::Color {
                    r: f64::from(color.r) * alpha,
                    g: f64::from(color.g) * alpha,
                    b: f64::from(color.b) * alpha,
                    a: alpha,
                }),
                store: wgpu::StoreOp::Store,
            },
        })],
        depth_stencil_attachment: None,
        timestamp_writes: None,
        occlusion_query_set: None,
        multiview_mask: None,
    });
}
