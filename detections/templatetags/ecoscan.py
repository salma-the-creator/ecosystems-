from django import template

register = template.Library()

STATUS_STYLES = {
    "reported": "bg-light-warning-container text-light-on-warning-container dark:bg-dark-warning-container dark:text-dark-on-warning-container",
    "verified": "bg-light-error-container text-light-on-error-container dark:bg-dark-error-container dark:text-dark-on-error-container",
    "cleaning": "bg-light-surface-container text-light-on-surface dark:bg-dark-surface-container-high dark:text-dark-on-surface",
    "cleaned": "bg-light-primary-container text-light-on-primary-container dark:bg-dark-primary-container dark:text-dark-on-primary-container",
    "dismissed": "bg-light-surface-container-low text-light-on-surface-variant dark:bg-dark-surface-container dark:text-dark-on-surface-variant",
}

DOT = {
    "reported": "bg-warm-amber",
    "verified": "bg-error",
    "cleaning": "bg-light-outline",
    "cleaned": "bg-fresh-green",
    "dismissed": "bg-light-outline-variant",
}


@register.filter
def status_classes(status):
    return STATUS_STYLES.get(status, STATUS_STYLES["dismissed"])


@register.filter
def status_dot(status):
    return DOT.get(status, "bg-light-outline")


@register.filter
def pct(value, digits=1):
    if value is None:
        return "—"
    return f"{value * 100:.{int(digits)}f}%"


@register.filter
def conf_color(value):
    """Bar colour by confidence (0-1)."""
    if value is None:
        return "bg-light-outline"
    if value >= 0.85:
        return "bg-warm-amber"
    if value >= 0.6:
        return "bg-fresh-green"
    return "bg-light-outline"


@register.filter
def coord(value, axis):
    if value is None:
        return "—"
    if axis == "lat":
        hemi = "N" if value >= 0 else "S"
    else:
        hemi = "E" if value >= 0 else "W"
    return f"{abs(value):.4f}° {hemi}"
