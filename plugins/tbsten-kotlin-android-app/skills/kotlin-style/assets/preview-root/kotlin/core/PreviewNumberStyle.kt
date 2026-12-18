/** How a number is changed in the panel. */
enum class PreviewNumberStyle {
    /** Dragged: quick for a rough value in a small range. */
    Slider,

    /** Typed: for an exact value, or a range too wide to drag (an id, a timestamp). */
    Field,

    /** Stepped with - and +: for going through the values one by one (a count, a page). */
    Stepper,
}
