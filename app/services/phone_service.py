from functools import lru_cache
import re

import phonenumbers
import pycountry


@lru_cache(maxsize=1)
def country_calling_codes():
    choices = []
    for calling_code, regions in phonenumbers.COUNTRY_CODE_TO_REGION_CODE.items():
        for region in regions:
            if region == '001':
                continue
            country = pycountry.countries.get(alpha_2=region)
            name = country.name if country else region
            choices.append((name, f'+{calling_code}', region))
    return sorted(choices, key=lambda choice: (choice[0].casefold(), choice[2]))


def phone_form_values(value):
    value = value or ''
    if value.startswith('+'):
        try:
            parsed = phonenumbers.parse(value, None)
        except phonenumbers.NumberParseException:
            return 'IN', value
        region = phonenumbers.region_code_for_number(parsed)
        available_regions = {choice[2] for choice in country_calling_codes()}
        if region in available_regions:
            return region, phonenumbers.national_significant_number(parsed)
    return 'IN', value


def phone_from_form(form, prefix='phone'):
    local_number = form.get(f'{prefix}_local')
    if local_number is None:
        return form.get(prefix, '').strip() or None
    local_number = local_number.strip()
    if not local_number:
        return None
    region = form.get(f'{prefix}_country_region', 'IN')
    valid_regions = {choice[2] for choice in country_calling_codes()}
    if region not in valid_regions:
        raise ValueError('Choose a valid country calling code.')
    try:
        parsed = phonenumbers.parse(local_number, None if local_number.startswith('+') else region)
    except phonenumbers.NumberParseException as error:
        raise ValueError('Enter a valid phone number for the selected country.') from error
    if not phonenumbers.is_valid_number(parsed):
        raise ValueError('Enter a valid phone number for the selected country.')
    return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
