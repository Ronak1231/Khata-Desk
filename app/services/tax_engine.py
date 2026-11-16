from decimal import Decimal, ROUND_HALF_UP


class TaxEngine:
    """GST calculation engine following Indian GST laws."""

    @staticmethod
    def calculate_gst(taxable_amount, gst_rate, company_state_code, party_state_code):
        """
        Calculate CGST, SGST, IGST based on place of supply.
        If company_state_code == party_state_code -> Intra-state (CGST + SGST)
        If company_state_code != party_state_code -> Inter-state (IGST)
        """
        taxable = Decimal(str(taxable_amount))
        rate = Decimal(str(gst_rate))

        is_intra_state = (company_state_code == party_state_code) or not party_state_code

        if is_intra_state:
            half_rate = (rate / Decimal('2')).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            cgst_rate = half_rate
            sgst_rate = half_rate
            igst_rate = Decimal('0.00')

            cgst_amount = (taxable * cgst_rate / Decimal('100')).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            sgst_amount = (taxable * sgst_rate / Decimal('100')).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            igst_amount = Decimal('0.00')
            total_tax = cgst_amount + sgst_amount
        else:
            cgst_rate = Decimal('0.00')
            sgst_rate = Decimal('0.00')
            igst_rate = rate

            cgst_amount = Decimal('0.00')
            sgst_amount = Decimal('0.00')
            igst_amount = (taxable * igst_rate / Decimal('100')).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            total_tax = igst_amount

        return {
            'is_intra_state': is_intra_state,
            'taxable_amount': taxable,
            'gst_rate': rate,
            'cgst_rate': cgst_rate,
            'cgst_amount': cgst_amount,
            'sgst_rate': sgst_rate,
            'sgst_amount': sgst_amount,
            'igst_rate': igst_rate,
            'igst_amount': igst_amount,
            'total_tax': total_tax,
            'total_amount': taxable + total_tax
        }
