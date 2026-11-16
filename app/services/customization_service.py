import json
import re


INVOICE_SECTIONS = {
    'heading': 'Invoice heading',
    'company': 'Company and invoice details',
    'customer': 'Bill to',
    'items': 'Items and totals',
    'tax': 'Tax summary',
    'custom_fields': 'Custom fields',
    'footer': 'Declaration, bank and signature',
}

DEFAULT_INVOICE_LAYOUT = {
    'order': list(INVOICE_SECTIONS),
    'title': 'TAX INVOICE',
    'footer_text': 'This is a Computer Generated Invoice',
    'margin_top': 8,
    'margin_right': 10,
    'margin_bottom': 18,
    'margin_left': 10,
    'accent': '#1d4ed8',
    'title_alignment': 'center',
}


def normalize_invoice_layout(raw):
    try:
        value = json.loads(raw) if isinstance(raw, str) else raw
    except (TypeError, ValueError):
        value = {}
    if not isinstance(value, dict):
        value = {}

    order = value.get('order')
    if isinstance(order, list) and len(order) == len(INVOICE_SECTIONS) - 1 and set(order) == set(INVOICE_SECTIONS) - {'custom_fields'}:
        order.insert(order.index('footer'), 'custom_fields')
    elif (
        not isinstance(order, list)
        or len(order) != len(INVOICE_SECTIONS)
        or set(order) != set(INVOICE_SECTIONS)
    ):
        order = list(INVOICE_SECTIONS)

    result = {'order': order}
    for key in ('title', 'footer_text'):
        text = value.get(key, DEFAULT_INVOICE_LAYOUT[key])
        result[key] = text.strip()[:120] if isinstance(text, str) and text.strip() else DEFAULT_INVOICE_LAYOUT[key]

    for key in ('margin_top', 'margin_right', 'margin_bottom', 'margin_left'):
        try:
            margin = int(value.get(key, DEFAULT_INVOICE_LAYOUT[key]))
        except (TypeError, ValueError):
            margin = DEFAULT_INVOICE_LAYOUT[key]
        result[key] = min(max(margin, 4), 30)
    result['margin_bottom'] = max(result['margin_bottom'], 18)

    accent = value.get('accent', DEFAULT_INVOICE_LAYOUT['accent'])
    result['accent'] = accent if isinstance(accent, str) and re.fullmatch(r'#[0-9a-fA-F]{6}', accent) else DEFAULT_INVOICE_LAYOUT['accent']
    alignment = value.get('title_alignment')
    result['title_alignment'] = alignment if alignment in {'left', 'center', 'right'} else 'center'
    return result


def invoice_layout_from_form(form):
    try:
        order = json.loads(form.get('section_order', ''))
    except (TypeError, ValueError):
        raise ValueError('Arrange the invoice sections again before saving.')
    layout = normalize_invoice_layout({
        'order': order,
        'title': form.get('invoice_title', ''),
        'footer_text': form.get('invoice_footer', ''),
        'margin_top': form.get('margin_top'),
        'margin_right': form.get('margin_right'),
        'margin_bottom': form.get('margin_bottom'),
        'margin_left': form.get('margin_left'),
        'accent': form.get('invoice_accent'),
        'title_alignment': form.get('title_alignment'),
    })
    if (
        not isinstance(order, list)
        or len(order) != len(INVOICE_SECTIONS)
        or set(order) != set(INVOICE_SECTIONS)
    ):
        raise ValueError('Invoice layout sections are invalid.')
    return json.dumps(layout)
