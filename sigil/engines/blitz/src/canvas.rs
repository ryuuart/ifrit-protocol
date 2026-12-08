//! The widget behind a canvas element.

use std::sync::Arc;

use anyrender::{AntiAliasing, PaintScene, Scene};
use blitz_dom::Widget;
use blitz_dom::node::ComputedStyles;
use kurbo::{Affine, Rect};
use peniko::{Blob, Fill, ImageAlphaType, ImageBrush, ImageData, ImageFormat};

/// The widget behind a canvas box.
///
/// workaround: a widget paints into a recorded scene, and a recorded scene
/// keeps no paint of a kind its own renderers do not know, so the canvas
/// cannot hand its picture across as one. It paints a marker image instead,
/// one pixel that nothing else can hold, and the recorder tells the taker
/// to put the canvas's picture where it finds the marker.
pub(crate) struct Canvas {
    marker: ImageData,
}

impl Canvas {
    pub(crate) fn new() -> Self {
        Self {
            marker: ImageData {
                data: Blob::new(Arc::new([0u8; 4])),
                format: ImageFormat::Rgba8,
                alpha_type: ImageAlphaType::Alpha,
                width: 1,
                height: 1,
            },
        }
    }

    /// The number the marker's pixels are known by, which the recorder
    /// finds in the image paints it is handed.
    pub(crate) fn marker(&self) -> u64 {
        self.marker.data.id()
    }
}

impl Widget for Canvas {
    fn paint(
        &mut self,
        _render_ctx: &mut dyn anyrender::RenderContext,
        _styles: &ComputedStyles,
        _width: u32,
        _height: u32,
        scale: f64,
    ) -> Scene {
        let mut scene = Scene::new();
        let brush = ImageBrush::new(self.marker.clone());
        scene.fill(
            Fill::NonZero,
            Affine::scale(scale),
            brush.as_ref(),
            None,
            &Rect::new(0.0, 0.0, 1.0, 1.0),
            AntiAliasing::Enabled,
        );
        scene
    }
}
