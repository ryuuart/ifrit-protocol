use kurbo::Affine;
use peniko::{BlendMode, Compose};
use sigil_picture::{Filter, Layer, Picture};

use crate::tree::enter;

/// Where and how an element is laid down in what holds it. None of it is in
/// the recording of the element, so an element that moves or fades is not
/// drawn again.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Placing {
    /// From the element's top left corner to that of what holds it.
    pub transform: Affine,
    /// Elements held together are painted from the least of these to the
    /// greatest, and in the order they are held where it is the same.
    pub depth: f64,
    /// Fades the element with all it holds. At 0 nothing of it is painted.
    pub opacity: f32,
    /// How the element with all it holds meets what is beneath it.
    pub blend: BlendMode,
    /// Blurs the element with all it holds, by this deviation in its units.
    pub blur: f32,
    /// Whether the element and all it holds are left out of the picture.
    pub hidden: bool,
}

impl Default for Placing {
    /// On the corner of what holds it, as it was drawn.
    fn default() -> Self {
        Self {
            transform: Affine::IDENTITY,
            depth: 0.0,
            opacity: 1.0,
            blend: BlendMode::default(),
            blur: 0.0,
            hidden: false,
        }
    }
}

impl Placing {
    /// The same with its opacity held to 0 to 1, or what is wrong with it.
    pub(crate) fn checked(self) -> Result<Self, &'static str> {
        if self.depth.is_nan() {
            return Err("a depth that is a number");
        }
        if !self.opacity.is_finite() {
            return Err("a finite opacity");
        }
        if !(self.blur.is_finite() && self.blur >= 0.0) {
            return Err("a blur of 0 or more");
        }
        Ok(Self { opacity: self.opacity.clamp(0.0, 1.0), ..self })
    }

    /// Whether anything of the element is painted.
    pub(crate) fn shown(&self) -> bool {
        !self.hidden && self.opacity > 0.0
    }

    /// The group the element is laid down as, when it is one.
    fn layer(&self) -> Option<Layer> {
        let plain = self.opacity == 1.0 && self.blend == BlendMode::default() && self.blur == 0.0;
        (!plain).then(|| Layer {
            transform: self.transform,
            blend: self.blend,
            opacity: self.opacity,
            filter: (self.blur > 0.0).then_some(Filter::Blur { sigma: self.blur }),
            ..Layer::default()
        })
    }

    /// Whether laying `drawing` down so changes nothing: it holds nothing,
    /// and does not take away what lies beneath where it holds nothing.
    pub(crate) fn lays_nothing(&self, drawing: &Picture) -> bool {
        drawing.is_empty() && self.blend.compose == Compose::SrcOver
    }

    /// What stands for an element, drawn from its own corner, as it is laid
    /// down on nothing.
    pub(crate) fn standing(&self, drawing: &Picture) -> Picture {
        if *self == Self::default() {
            return drawing.clone();
        }
        let mut standing = Picture::new();
        if self.shown() && !self.lays_nothing(drawing) {
            self.lay(drawing, &mut standing);
        }
        standing
    }

    /// Lays down what stands for an element, drawn from its own corner.
    ///
    /// This is the one place an element is entered into what holds it.
    pub(crate) fn lay(&self, drawing: &Picture, onto: &mut Picture) {
        match self.layer() {
            None => enter(drawing, self.transform, onto),
            Some(layer) => {
                onto.push(layer);
                enter(drawing, self.transform, onto);
                onto.pop();
            }
        }
    }
}
