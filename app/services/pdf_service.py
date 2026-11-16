from html import escape
from io import BytesIO
from decimal import Decimal
from PIL import Image as PILImage
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, KeepTogether
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_RIGHT, TA_CENTER
from reportlab.pdfgen import canvas
from app.utils import amount_in_words, format_indian_number
from app.services.customization_service import DEFAULT_INVOICE_LAYOUT, normalize_invoice_layout
from app.services.custom_field_service import values_for_records


# ─── Page dimensions ───────────────────────────────────────────────
PAGE_W = A4[0]  # 595.27 pt ≈ 210 mm
USABLE_W = PAGE_W - 20 * mm  # 190 mm usable width (10mm each margin)

# ─── Colour palette ────────────────────────────────────────────────
HEADER_BG = colors.HexColor('#f5f5f5')
BORDER_COLOR = colors.black
LIGHT_GRID = colors.HexColor('#cccccc')
WHITE = colors.white


class NumberedCanvas(canvas.Canvas):
    """Canvas that adds page numbers, footer declaration, and jurisdiction line."""

    def __init__(self, *args, **kwargs):
        self.company_name = kwargs.pop('company_name', '')
        self.company_state = kwargs.pop('company_state', 'MAHARASHTRA')
        self.footer_text = kwargs.pop('footer_text', 'This is a Computer Generated Invoice')
        self.left_margin = kwargs.pop('left_margin', 10 * mm)
        self.right_margin = kwargs.pop('right_margin', 10 * mm)
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_footer(num_pages)
            super().showPage()
        super().save()

    def _draw_footer(self, page_count):
        self.saveState()
        # Jurisdiction line
        self.setFont("Helvetica-Bold", 7)
        center_x = self.left_margin + (PAGE_W - self.left_margin - self.right_margin) / 2
        self.drawCentredString(center_x, 14 * mm,
                               f"SUBJECT TO {self.company_state.upper()} JURISDICTION")
        # Computer generated invoice
        self.setFont("Helvetica", 6.5)
        self.drawCentredString(center_x, 10 * mm, self.footer_text)
        self.drawRightString(PAGE_W - self.right_margin, 6 * mm,
                             f"Page {self._pageNumber} of {page_count}")
        self.restoreState()


class PDFService:

    @staticmethod
    def _s(name, parent, **kw):
        """Quick paragraph-style factory."""
        return ParagraphStyle(name, parent=parent, **kw)

    @staticmethod
    def generate_invoice_pdf(voucher, company, customer, output_path):
        """
        Generate a professional GST Tax Invoice PDF in the exact Tally Prime
        format with logo, structured header, items table, tax breakdown, bank
        details, declaration and signature block.
        """

        layout = normalize_invoice_layout(
            getattr(getattr(company, 'settings', None), 'invoice_layout', None) or DEFAULT_INVOICE_LAYOUT
        )
        left_margin = layout['margin_left'] * mm
        right_margin = layout['margin_right'] * mm
        usable_w = PAGE_W - left_margin - right_margin
        accent_color = colors.HexColor(layout['accent'])
        header_bg = colors.Color(
            1 - (1 - accent_color.red) * 0.12,
            1 - (1 - accent_color.green) * 0.12,
            1 - (1 - accent_color.blue) * 0.12,
        )
        border_color = accent_color
        light_grid = colors.Color(
            (accent_color.red + 0.72) / 2,
            (accent_color.green + 0.72) / 2,
            (accent_color.blue + 0.72) / 2,
        )
        USABLE_W = usable_w
        HEADER_BG = header_bg
        BORDER_COLOR = border_color
        LIGHT_GRID = light_grid

        doc = SimpleDocTemplate(
            output_path,
            pagesize=A4,
            leftMargin=left_margin,
            rightMargin=right_margin,
            topMargin=layout['margin_top'] * mm,
            bottomMargin=layout['margin_bottom'] * mm,
        )

        base = getSampleStyleSheet()

        # ── Style definitions ──────────────────────────────────────
        s_title = PDFService._s('S_Title', base['Normal'],
                                fontName='Helvetica-Bold', fontSize=12,
                                alignment={
                                    'left': TA_LEFT,
                                    'center': TA_CENTER,
                                    'right': TA_RIGHT,
                                }[layout['title_alignment']], textColor=accent_color, spaceAfter=2)

        s_co_name = PDFService._s('S_CoName', base['Normal'],
                                  fontName='Helvetica-Bold', fontSize=9,
                                  leading=11)

        s_bold = PDFService._s('S_Bold', base['Normal'],
                               fontName='Helvetica-Bold', fontSize=7.5,
                               leading=9.5)

        s_norm = PDFService._s('S_Norm', base['Normal'],
                               fontName='Helvetica', fontSize=7.5,
                               leading=9.5)

        s_small = PDFService._s('S_Small', base['Normal'],
                                fontName='Helvetica', fontSize=6.8,
                                leading=8.5)

        s_small_b = PDFService._s('S_SmallB', base['Normal'],
                                  fontName='Helvetica-Bold', fontSize=6.8,
                                  leading=8.5)

        s_right = PDFService._s('S_Right', base['Normal'],
                                fontName='Helvetica', fontSize=7.5,
                                leading=9.5, alignment=TA_RIGHT)

        s_right_b = PDFService._s('S_RightB', base['Normal'],
                                  fontName='Helvetica-Bold', fontSize=7.5,
                                  leading=9.5, alignment=TA_RIGHT)

        s_center = PDFService._s('S_Center', base['Normal'],
                                 fontName='Helvetica', fontSize=7.5,
                                 leading=9.5, alignment=TA_CENTER)

        s_decl = PDFService._s('S_Decl', base['Normal'],
                               fontName='Helvetica', fontSize=6,
                               leading=7.5)

        # Helper
        def P(text, style=s_norm):
            return Paragraph(str(text), style)

        def PB(text, style=s_bold):
            return Paragraph(str(text), style)

        def fmtN(val):
            """Format number Indian style."""
            return format_indian_number(val)

        sections = {
            key: []
            for key in ('heading', 'company', 'customer', 'items', 'tax', 'custom_fields', 'footer')
        }

        # ═══════════════════════════════════════════════════════════
        # 1. TITLE: "TAX INVOICE"
        # ═══════════════════════════════════════════════════════════
        sections['heading'].append(Paragraph(escape(layout['title']), s_title))
        sections['heading'].append(Spacer(1, 1.5 * mm))

        # ═══════════════════════════════════════════════════════════
        # 2. MASTER HEADER BOX  (Company + Invoice details)
        #    Layout:  [ Logo + Company Info  |  Invoice Grid ]
        #    The right side has a 2-col sub-grid for Invoice fields.
        # ═══════════════════════════════════════════════════════════

        # -- Logo --
        logo_img = None
        logo_data = getattr(getattr(company, 'settings', None), 'logo_data', None)
        if logo_data:
            try:
                logo_img = Image(
                    BytesIO(logo_data),
                    width=16 * mm,
                    height=16 * mm,
                    kind='proportional',
                )
                logo_img.hAlign = 'LEFT'
            except (OSError, ValueError):
                logo_img = None

        # -- Company info paragraph --
        addr_lines = escape(company.address or '').replace('\n', '<br/>')
        state_line = ', '.join(value for value in (
            escape(company.state or ''),
            f"Code: {escape(company.state_code or '')}" if company.state_code else '',
            escape(company.pin_code or ''),
            escape(company.country or ''),
        ) if value)
        co_text = f"""<b>{escape(company.name)}</b><br/>
{escape(company.mailing_name or '')}<br/>
{addr_lines}<br/>
{state_line}<br/>
E-Mail : {escape(company.email or 'N/A')}<br/>
Website : {escape(company.website or 'N/A')}"""

        gstin_line = f"GSTIN/UIN : <b>{escape(company.gstin or 'N/A')}</b> &nbsp; PAN : <b>{escape(company.pan or 'N/A')}</b>"
        phone_line = f"Contact : {escape(company.phone or 'N/A')}"

        co_full_text = f"""{co_text}<br/>
{gstin_line}<br/>
{phone_line}"""

        if logo_img:
            co_inner = Table(
                [[logo_img, P(co_full_text, s_norm)]],
                colWidths=[18 * mm, 72 * mm],
            )
        else:
            co_inner = Table(
                [[P(co_full_text, s_norm)]],
                colWidths=[90 * mm],
            )
        co_inner.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('LEFTPADDING', (0, 0), (-1, -1), 1),
            ('RIGHTPADDING', (0, 0), (-1, -1), 1),
            ('TOPPADDING', (0, 0), (-1, -1), 1),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 1),
        ]))

        # -- Right side: Invoice details grid --
        inv_no = voucher.voucher_number
        inv_uid = voucher.unique_invoice_id or ''
        inv_date = voucher.date.strftime('%d-%b-%Y') if voucher.date else ''
        ref_no = voucher.reference_no or ''

        inv_rows = [
            [P("Invoice No.", s_small_b),             P(f"<b>{escape(inv_no)}</b>", s_small_b),
             P("Dated", s_small_b), P(f"<b>{inv_date}</b>", s_small_b)],
            [P("Delivery Note", s_small), P(ref_no, s_small),
             P("Mode/Terms of Payment", s_small), P("", s_small)],
            [P("Reference No. & Date.", s_small), P("", s_small),
             P("Other References", s_small), P("", s_small)],
            [P("Buyer's Order No.", s_small), P("", s_small),
             P("Dated", s_small), P("", s_small)],
            [P("Dispatch Doc No.", s_small), P("", s_small),
             P("Delivery Note Date", s_small), P("", s_small)],
            [P("Dispatched through", s_small), P("", s_small),
             P("Destination", s_small), P("", s_small)],
        ]

        right_col_w = 95 * mm
        inv_grid = Table(
            inv_rows,
            colWidths=[right_col_w * 0.28, right_col_w * 0.22,
                       right_col_w * 0.28, right_col_w * 0.22],
        )
        inv_grid.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('INNERGRID', (0, 0), (-1, -1), 0.4, LIGHT_GRID),
            ('BOX', (0, 0), (-1, -1), 0.4, LIGHT_GRID),
            ('TOPPADDING', (0, 0), (-1, -1), 1.5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 1.5),
            ('LEFTPADDING', (0, 0), (-1, -1), 2),
            ('RIGHTPADDING', (0, 0), (-1, -1), 2),
        ]))

        # -- Assemble header master --
        left_col_w = USABLE_W - right_col_w
        header_master = Table(
            [[co_inner, inv_grid]],
            colWidths=[left_col_w, right_col_w],
        )
        header_master.setStyle(TableStyle([
            ('BOX', (0, 0), (-1, -1), 0.8, BORDER_COLOR),
            ('INNERGRID', (0, 0), (-1, -1), 0.4, BORDER_COLOR),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('TOPPADDING', (0, 0), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
            ('LEFTPADDING', (0, 0), (0, 0), 3),
            ('RIGHTPADDING', (0, 0), (0, 0), 2),
        ]))
        sections['company'].append(header_master)

        # ═══════════════════════════════════════════════════════════
        # 3. BUYER (BILL TO) + Terms of Delivery row
        # ═══════════════════════════════════════════════════════════
        cust_name = (customer.name if customer
                     else (voucher.party_ledger.name if voucher.party_ledger else 'Cash Customer'))
        cust_addr = (customer.address if customer else '') or ''
        cust_gstin = (customer.gstin if customer else 'N/A') or 'N/A'
        cust_state = (customer.state if customer else company.state) or ''
        cust_state_code = (customer.state_code if customer else company.state_code) or ''
        if customer:
            address_parts = [
                customer.address,
                ', '.join(part for part in (customer.city, customer.state) if part),
                ' '.join(part for part in (customer.pincode, customer.country) if part),
            ]
        else:
            address_parts = [cust_addr, cust_state, company.pin_code, company.country]
        buyer_address = '<br/>'.join(escape(value) for value in address_parts if value)
        buyer_details = [
            f'GSTIN/UIN : <b>{escape(cust_gstin)}</b>',
            f'State : {escape(cust_state)}, Code : <b>{escape(cust_state_code)}</b>',
        ]
        if customer:
            if customer.pan:
                buyer_details.append(f'PAN : <b>{escape(customer.pan)}</b>')
            if customer.contact_person:
                buyer_details.append(f'Contact : {escape(customer.contact_person)}')
            if customer.phone:
                buyer_details.append(f'Phone : {escape(customer.phone)}')
            if customer.mobile:
                buyer_details.append(f'Mobile : {escape(customer.mobile)}')
            if customer.email:
                buyer_details.append(f'Email : {escape(customer.email)}')
            if customer.shipping_address:
                buyer_details.append(
                    f'Ship to : {escape(customer.shipping_address).replace(chr(10), "<br/>")}'
                )

        buyer_text = '<b>Buyer (Bill to)</b><br/>' + '<br/>'.join([
            f'<b>{escape(cust_name)}</b>',
            buyer_address,
            *buyer_details,
        ])

        terms_row = [
            [P("Buyer's Ord. Ref", s_small), P("", s_small),
             P("Dt. of Inv. Loading", s_small), P("", s_small)],
            [P("Out of Loading", s_small), P("", s_small),
             P("Out Of Inv. Grading", s_small), P("", s_small)],
            [P("Terms of Delivery", s_small), P("", s_small), P("", s_small), P("", s_small)],
        ]

        terms_grid = Table(
            terms_row,
            colWidths=[right_col_w * 0.28, right_col_w * 0.22,
                       right_col_w * 0.28, right_col_w * 0.22],
        )
        terms_grid.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('INNERGRID', (0, 0), (-1, -1), 0.4, LIGHT_GRID),
            ('BOX', (0, 0), (-1, -1), 0.4, LIGHT_GRID),
            ('TOPPADDING', (0, 0), (-1, -1), 1.5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 1.5),
            ('LEFTPADDING', (0, 0), (-1, -1), 2),
            ('RIGHTPADDING', (0, 0), (-1, -1), 2),
        ]))

        buyer_master = Table(
            [[P(buyer_text, s_norm), terms_grid]],
            colWidths=[left_col_w, right_col_w],
        )
        buyer_master.setStyle(TableStyle([
            ('BOX', (0, 0), (-1, -1), 0.8, BORDER_COLOR),
            ('INNERGRID', (0, 0), (-1, -1), 0.4, BORDER_COLOR),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('TOPPADDING', (0, 0), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
            ('LEFTPADDING', (0, 0), (0, 0), 3),
        ]))
        sections['customer'].append(buyer_master)

        # ═══════════════════════════════════════════════════════════
        # 4. ITEMS TABLE
        # ═══════════════════════════════════════════════════════════
        col_widths = [
            10 * mm,   # Sl No.
            62 * mm,   # Description of Goods
            18 * mm,   # HSN/SAC
            20 * mm,   # Quantity
            20 * mm,   # Rate
            12 * mm,   # per (unit)
            20 * mm,   # Disc.%
            28 * mm,   # Amount
        ]

        headers = ['Sl\nNo.', 'Description of Goods', 'HSN/SAC',
                    'Quantity', 'Rate', 'per', 'Disc.%', 'Amount']
        header_row = [PB(h, s_small_b) for h in headers]
        item_data = [header_row]

        sl_no = 1
        total_qty = Decimal('0.000')
        subtotal = Decimal('0.00')

        for line in voucher.lines:
            if line.item_id:
                desc = line.item.name if line.item else (line.narration or '')
                hsn = line.hsn_sac or (line.item.hsn_sac if line.item else '') or ''
                qty = line.quantity
                unit_str = ''
                if line.unit:
                    unit_str = line.unit.symbol
                elif line.item and line.item.unit:
                    unit_str = line.item.unit.symbol
                rate = line.rate
                disc_pct = line.discount_percent
                amt = line.amount

                total_qty += qty
                subtotal += amt

                qty_display = f"{qty:.2f}" if qty else ''
                # Add unit next to quantity in TallyPrime style
                if unit_str and qty:
                    qty_display = f"{qty:.3f} {unit_str}"

                item_data.append([
                    P(str(sl_no), s_small),
                    P(desc, s_norm),
                    P(hsn, s_small),
                    P(qty_display, s_right),
                    P(fmtN(rate), s_right),
                    P(unit_str, s_center),
                    P(f"{disc_pct}%" if disc_pct else '', s_right),
                    P(f"<b>{fmtN(amt)}</b>", s_right_b),
                ])
                sl_no += 1

        # Empty spacer rows (like Tally, push tax lines to bottom)
        min_item_rows = 3
        current_items = sl_no - 1
        for _ in range(max(0, min_item_rows - current_items)):
            item_data.append([''] * 8)

        # ── Tax lines within the items table ──
        cgst = voucher.cgst_amount or Decimal('0')
        sgst = voucher.sgst_amount or Decimal('0')
        igst = voucher.igst_amount or Decimal('0')
        round_off = voucher.round_off or Decimal('0')

        # Find tax rates from first item line
        cgst_rate = Decimal('0')
        sgst_rate = Decimal('0')
        igst_rate = Decimal('0')
        for line in voucher.lines:
            if line.item_id:
                cgst_rate = line.cgst_rate or Decimal('0')
                sgst_rate = line.sgst_rate or Decimal('0')
                igst_rate = line.igst_rate or Decimal('0')
                break

        if cgst > 0:
            item_data.append([
                '', PB(f"OUTPUT CGST {cgst_rate}%", s_small_b), '', '',
                P(fmtN(subtotal), s_right), '', P(f"{cgst_rate}%", s_right),
                P(fmtN(cgst), s_right),
            ])
        if sgst > 0:
            item_data.append([
                '', PB(f"OUTPUT SGST {sgst_rate}%", s_small_b), '', '',
                P(fmtN(subtotal), s_right), '', P(f"{sgst_rate}%", s_right),
                P(fmtN(sgst), s_right),
            ])
        if igst > 0:
            item_data.append([
                '', PB(f"OUTPUT IGST {igst_rate}%", s_small_b), '', '',
                P(fmtN(subtotal), s_right), '', P(f"{igst_rate}%", s_right),
                P(fmtN(igst), s_right),
            ])
        if round_off != 0:
            item_data.append([
                '', PB("ROUND OFF", s_small_b), '', '', '', '', '',
                P(fmtN(round_off), s_right),
            ])

        # ── TOTAL row ──
        total_amount = voucher.total_amount or Decimal('0')
        item_data.append([
            '', PB("<b>Total</b>", s_bold), '', PB(f"<b>{total_qty:.3f}</b>", s_right_b),
            '', '', '', PB(f"<b>₹ {fmtN(total_amount)}</b>", s_right_b),
        ])

        items_table = Table(item_data, colWidths=col_widths, repeatRows=1)
        items_table.setStyle(TableStyle([
            # Box & grid
            ('BOX', (0, 0), (-1, -1), 0.8, BORDER_COLOR),
            ('INNERGRID', (0, 0), (-1, 0), 0.4, BORDER_COLOR),  # header grid
            ('LINEBELOW', (0, 0), (-1, 0), 0.8, BORDER_COLOR),  # header bottom line
            ('LINEABOVE', (0, -1), (-1, -1), 0.8, BORDER_COLOR),  # total top line
            ('LINEBELOW', (0, -1), (-1, -1), 0.8, BORDER_COLOR),
            # Column separators
            ('LINEBEFORE', (1, 0), (1, -1), 0.4, LIGHT_GRID),
            ('LINEBEFORE', (2, 0), (2, -1), 0.4, LIGHT_GRID),
            ('LINEBEFORE', (3, 0), (3, -1), 0.4, LIGHT_GRID),
            ('LINEBEFORE', (4, 0), (4, -1), 0.4, LIGHT_GRID),
            ('LINEBEFORE', (5, 0), (5, -1), 0.4, LIGHT_GRID),
            ('LINEBEFORE', (6, 0), (6, -1), 0.4, LIGHT_GRID),
            ('LINEBEFORE', (7, 0), (7, -1), 0.4, LIGHT_GRID),
            # Header background
            ('BACKGROUND', (0, 0), (-1, 0), HEADER_BG),
            # Alignment
            ('ALIGN', (0, 0), (0, -1), 'CENTER'),   # Sl No
            ('ALIGN', (3, 1), (3, -1), 'RIGHT'),     # Qty
            ('ALIGN', (4, 1), (4, -1), 'RIGHT'),     # Rate
            ('ALIGN', (5, 1), (5, -1), 'CENTER'),    # per
            ('ALIGN', (6, 1), (6, -1), 'RIGHT'),     # Disc
            ('ALIGN', (7, 1), (7, -1), 'RIGHT'),     # Amount
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            # Padding
            ('TOPPADDING', (0, 0), (-1, -1), 2),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
            ('LEFTPADDING', (0, 0), (-1, -1), 2),
            ('RIGHTPADDING', (0, 0), (-1, -1), 3),
            # Total row styling
            ('BACKGROUND', (0, -1), (-1, -1), HEADER_BG),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ]))
        sections['items'].append(items_table)

        # ═══════════════════════════════════════════════════════════
        # 5. AMOUNT IN WORDS  +  Unique Invoice ID
        # ═══════════════════════════════════════════════════════════
        words_line = f"Amount Chargeable (in words)<br/><b>INR {amount_in_words(total_amount)}</b>"
        uid_line = ""
        if voucher.unique_invoice_id:
            uid_line = f"Unique Bill Ref : <b>{voucher.unique_invoice_id}</b>"

        words_table = Table(
            [[P(words_line, s_norm), P(uid_line, s_right)]],
            colWidths=[USABLE_W * 0.70, USABLE_W * 0.30],
        )
        words_table.setStyle(TableStyle([
            ('BOX', (0, 0), (-1, -1), 0.8, BORDER_COLOR),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
            ('LEFTPADDING', (0, 0), (-1, -1), 3),
            ('RIGHTPADDING', (0, 0), (-1, -1), 3),
        ]))
        sections['items'].append(words_table)

        # ═══════════════════════════════════════════════════════════
        # 6. GST TAX BREAKDOWN TABLE
        # ═══════════════════════════════════════════════════════════
        gst_headers = [
            'HSN/SAC', 'Taxable\nValue',
            'Central Tax\nRate', 'Central Tax\nAmount',
            'State Tax\nRate', 'State Tax\nAmount',
            'Total\nTax Amount'
        ]
        gst_data = [[PB(h, s_small_b) for h in gst_headers]]

        taxable_sum = Decimal('0.00')
        cgst_sum = Decimal('0.00')
        sgst_sum = Decimal('0.00')
        igst_sum = Decimal('0.00')

        for line in voucher.lines:
            if line.item_id:
                taxable_sum += line.amount
                cgst_sum += (line.cgst_amount or Decimal('0'))
                sgst_sum += (line.sgst_amount or Decimal('0'))
                igst_sum += (line.igst_amount or Decimal('0'))
                gst_data.append([
                    P(line.hsn_sac or 'N/A', s_small),
                    P(fmtN(line.amount), s_right),
                    P(f"{line.cgst_rate or 0}%", s_center),
                    P(fmtN(line.cgst_amount or 0), s_right),
                    P(f"{line.sgst_rate or 0}%", s_center),
                    P(fmtN(line.sgst_amount or 0), s_right),
                    P(fmtN((line.cgst_amount or 0) + (line.sgst_amount or 0) + (line.igst_amount or 0)), s_right),
                ])

        tot_tax = cgst_sum + sgst_sum + igst_sum
        gst_data.append([
            PB("Total", s_small_b),
            PB(fmtN(taxable_sum), s_right_b),
            P("", s_small),
            PB(fmtN(cgst_sum), s_right_b),
            P("", s_small),
            PB(fmtN(sgst_sum), s_right_b),
            PB(fmtN(tot_tax), s_right_b),
        ])

        gst_col_w = [25 * mm, 28 * mm, 22 * mm, 26 * mm, 22 * mm, 26 * mm, 27 * mm]
        # Adjust to fill exactly USABLE_W
        diff = USABLE_W - sum(gst_col_w)
        gst_col_w[1] += diff  # give slack to 'Taxable Value' column

        gst_table = Table(gst_data, colWidths=gst_col_w, repeatRows=1)
        gst_table.setStyle(TableStyle([
            ('BOX', (0, 0), (-1, -1), 0.8, BORDER_COLOR),
            ('INNERGRID', (0, 0), (-1, -1), 0.4, LIGHT_GRID),
            ('BACKGROUND', (0, 0), (-1, 0), HEADER_BG),
            ('LINEBELOW', (0, 0), (-1, 0), 0.6, BORDER_COLOR),
            ('LINEABOVE', (0, -1), (-1, -1), 0.6, BORDER_COLOR),
            ('ALIGN', (1, 1), (1, -1), 'RIGHT'),
            ('ALIGN', (2, 1), (2, -1), 'CENTER'),
            ('ALIGN', (3, 1), (3, -1), 'RIGHT'),
            ('ALIGN', (4, 1), (4, -1), 'CENTER'),
            ('ALIGN', (5, 1), (5, -1), 'RIGHT'),
            ('ALIGN', (6, 1), (6, -1), 'RIGHT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 2),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
            ('LEFTPADDING', (0, 0), (-1, -1), 2),
            ('RIGHTPADDING', (0, 0), (-1, -1), 2),
        ]))
        sections['tax'].append(gst_table)

        # ── Tax amount in words ──
        tax_words = f"Tax Amount (in words) : <b>INR {amount_in_words(tot_tax)}</b>"
        tw_table = Table(
            [[P(tax_words, s_small)]],
            colWidths=[USABLE_W],
        )
        tw_table.setStyle(TableStyle([
            ('BOX', (0, 0), (-1, -1), 0.8, BORDER_COLOR),
            ('TOPPADDING', (0, 0), (-1, -1), 2),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
            ('LEFTPADDING', (0, 0), (-1, -1), 3),
        ]))
        sections['tax'].append(tw_table)

        # ═══════════════════════════════════════════════════════════
        # 7. DECLARATION + BANK DETAILS + SIGNATURE
        # ═══════════════════════════════════════════════════════════
        declaration_text = """<b>Declaration:</b><br/>
We declare that this invoice shows the actual price of the<br/>
goods described and that all particulars are true and correct."""

        bank_text = f"""<b>Company's Bank Details</b><br/>
Bank Name : <b>{company.bank_name or 'N/A'}</b><br/>
A/c No. : <b>{company.bank_account_no or 'N/A'}</b><br/>
Branch &amp; IFS Code : <b>{company.bank_branch or 'N/A'} &amp; {company.bank_ifsc or 'N/A'}</b>"""

        # Build as: [ Declaration (left-bottom) | Bank + Sig (right) ]
        left_footer = P(declaration_text, s_decl)
        right_top = P(bank_text, s_small)
        signature_content = getattr(getattr(company, 'settings', None), 'signature_data', None)
        signature_image = None
        if signature_content:
            try:
                signature_image = Image(
                    BytesIO(signature_content),
                    width=35 * mm,
                    height=14 * mm,
                    kind='proportional',
                )
                signature_image.hAlign = 'RIGHT'
            except (OSError, ValueError):
                signature_image = None
        signature_style = PDFService._s(
            'SigR', base['Normal'], fontName='Helvetica', fontSize=7,
            leading=9, alignment=TA_RIGHT,
        )
        signatory_rows = [
            [P(f"for <b>{escape(company.name.upper())}</b>", signature_style)],
        ]
        if signature_image:
            signatory_rows.append([signature_image])
        else:
            signatory_rows.append([Spacer(1, 14 * mm)])
        signatory_rows.append([P('Authorised Signatory', signature_style)])
        footer_right_inner_w = USABLE_W * 0.50 - 8 * mm
        right_sig = Table(signatory_rows, colWidths=[footer_right_inner_w])
        right_sig.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('LEFTPADDING', (0, 0), (-1, -1), 0),
            ('RIGHTPADDING', (0, 0), (-1, -1), 0),
            ('TOPPADDING', (0, 0), (-1, -1), 1),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 1),
        ]))

        right_footer_inner = Table(
            [[right_top], [right_sig]],
            colWidths=[footer_right_inner_w],
        )
        right_footer_inner.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('LEFTPADDING', (0, 0), (-1, -1), 0),
            ('RIGHTPADDING', (0, 0), (-1, -1), 0),
            ('TOPPADDING', (0, 0), (-1, -1), 2),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 1),
            ('LINEBELOW', (0, 0), (0, 0), 0.3, LIGHT_GRID),
        ]))

        footer_master = Table(
            [[left_footer, right_footer_inner]],
            colWidths=[USABLE_W * 0.50, USABLE_W * 0.50],
        )
        footer_master.setStyle(TableStyle([
            ('BOX', (0, 0), (-1, -1), 0.8, BORDER_COLOR),
            ('INNERGRID', (0, 0), (-1, -1), 0.4, BORDER_COLOR),
            ('VALIGN', (0, 0), (0, 0), 'BOTTOM'),
            ('VALIGN', (1, 0), (1, 0), 'TOP'),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ('LEFTPADDING', (0, 0), (-1, -1), 4),
            ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ]))
        sections['footer'].append(footer_master)

        custom_blocks = []
        voucher_fields = values_for_records(
            company.id, 'voucher', [voucher.id], pdf_only=True
        ).get(voucher.id, [])
        customer_fields = (
            values_for_records(company.id, 'customer', [customer.id], pdf_only=True).get(customer.id, [])
            if customer and customer.company_id == company.id else []
        )
        item_ids = {
            line.item_id for line in voucher.lines
            if line.item_id and line.item and line.item.company_id == company.id
        }
        product_fields = values_for_records(
            company.id, 'product', item_ids, pdf_only=True
        )

        def append_custom_block(title, rows):
            if not rows:
                return
            custom_blocks.append(Paragraph(escape(title), s_bold))
            custom_rows = [[P('Field', s_small_b), P('Value', s_small_b)]]
            custom_rows.extend([
                [P(escape(label), s_small), P(escape(value), s_small)]
                for label, value in rows
            ])
            table = Table(custom_rows, colWidths=[USABLE_W * 0.35, USABLE_W * 0.65])
            table.setStyle(TableStyle([
                ('BOX', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
                ('INNERGRID', (0, 0), (-1, -1), 0.3, LIGHT_GRID),
                ('BACKGROUND', (0, 0), (-1, 0), HEADER_BG),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('TOPPADDING', (0, 0), (-1, -1), 3),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
                ('LEFTPADDING', (0, 0), (-1, -1), 4),
                ('RIGHTPADDING', (0, 0), (-1, -1), 4),
            ]))
            custom_blocks.append(table)
            custom_blocks.append(Spacer(1, 2 * mm))

        append_custom_block('Invoice custom fields', voucher_fields)
        append_custom_block('Customer custom fields', customer_fields)
        for item_id in sorted(product_fields):
            item = next((line.item for line in voucher.lines if line.item_id == item_id), None)
            append_custom_block(
                f"Product custom fields - {item.name if item else item_id}",
                product_fields[item_id],
            )
        sections['custom_fields'].extend(custom_blocks)

        # ═══════════════════════════════════════════════════════════
        # BUILD PDF
        # ═══════════════════════════════════════════════════════════
        story = [
            element
            for section in layout['order']
            for element in sections[section]
        ]

        def make_canvas(filename, pagesize, **kwargs):
            return NumberedCanvas(
                filename, pagesize=pagesize,
                company_name=company.name,
                company_state=company.state or 'Maharashtra',
                footer_text=layout['footer_text'],
                left_margin=left_margin,
                right_margin=right_margin,
                **kwargs
            )

        doc.build(story, canvasmaker=make_canvas)
        return output_path
