/** @file
 * The floor CSS's automatic minimum gives a text leaf in a column, the
 * alignment a text leaf an arranging operator places is measured at, and
 * the pass that writes both into each text leaf's flex style.
 */

#include "layout/FlexItems.h"

#include <sigilweave/paragraph/Paragraph.h>

#include "runtime/ComposeRuntime.h"

namespace sigil::compose {

using namespace detail;

namespace detail {

bool linesRunAcrossAColumn(const Instance& inst) {
  if (!inst.yoga || !inst.paragraph || inst.description->kind != Kind::Text)
    return false;
  if (inst.computed.clipContent) return false;
  if (inst.description->textData && inst.description->textData->onPath)
    return false;
  if (inst.paragraph->writingMode() != sigil::weave::WritingMode::kHorizontal)
    return false;
  // An absolute item, a pinned one and every child of a stack stand out
  // of the line whatever their container is. Read off the declarations
  // rather than Yoga's style, which a stack writes after its children's.
  const LayoutProps& layout = inst.computed.layout;
  if (layout.absolute || layout.centerAt.has_value() ||
      (inst.parent && inst.parent->description->kind == Kind::Stack))
    return false;
  const Instance* container = flexContainerOf(inst);
  return container && container->yoga && !container->description->arranges() &&
         !mainAxisHorizontal(container->computed.layout.direction);
}

bool keepsItsLines(const Instance& inst) {
  const LayoutProps& layout = inst.computed.layout;
  return layout.minHeight.unit == Dimension::Unit::Auto &&
         layout.basis.unit == Dimension::Unit::Auto &&
         linesRunAcrossAColumn(inst);
}

YGAlign toYogaAlign(Align alignment) {
  switch (alignment) {
    case Align::Auto:
      return YGAlignAuto;
    case Align::Start:
      return YGAlignFlexStart;
    case Align::Center:
      return YGAlignCenter;
    case Align::End:
      return YGAlignFlexEnd;
    case Align::Stretch:
      return YGAlignStretch;
    case Align::Baseline:
      return YGAlignBaseline;
  }
  return YGAlignAuto;
}

YGAlign crossAlignmentOf(const Instance& inst) {
  const Align self = inst.computed.layout.alignSelf;
  if (inst.description->kind != Kind::Text) return toYogaAlign(self);
  const Instance* container = flexContainerOf(inst);
  if (!container || !container->description->arranges())
    return toYogaAlign(self);
  const Align resolved =
      self != Align::Auto ? self : container->computed.layout.alignItems;
  return toYogaAlign(resolved == Align::Stretch ? Align::Start : self);
}

}  // namespace detail

void Composer::Impl::settleTextItems(Instance& inst) {
  // A leaf's floor reads its container's direction and its own paragraph,
  // and its alignment under an operator reads whether its container
  // arranges and how it aligns its items, all of which change without the
  // leaf's own style being written again, so both are settled over the
  // whole tree each time layout runs. Writing the value a node already
  // holds leaves it clean.
  if (inst.yoga && inst.description->kind == Kind::Text) {
    YGNodeStyleSetFlexShrink(
        inst.yoga, keepsItsLines(inst) ? 0.0f : inst.computed.layout.shrink);
    YGNodeStyleSetAlignSelf(inst.yoga, crossAlignmentOf(inst));
  }
  for (const auto& child : inst.children)
    if (child) settleTextItems(*child);
}

}  // namespace sigil::compose
