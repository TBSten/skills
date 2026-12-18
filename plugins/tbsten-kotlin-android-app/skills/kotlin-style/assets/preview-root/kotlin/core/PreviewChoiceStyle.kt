/** How the choices of a parameter (its hints, the entries of an enum) are laid out in the panel. */
enum class PreviewChoiceStyle {
    /** [Row] for a few choices, [Dropdown] for more: a long row has to be scrolled to find a choice. */
    Auto,

    /** Side by side; one tap picks. */
    Row,

    /** Only the picked one is shown; tap it to unfold the list. */
    Dropdown,

    /** One under another, all visible. */
    Radio,
}
