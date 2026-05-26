import re
from odoo import models, fields, api
from odoo.exceptions import ValidationError

class ResPartner(models.Model):
    _inherit = 'res.partner'

    @api.constrains('vat')
    def _check_nif_angola(self):
        for partner in self:
            if partner.country_id and partner.country_id.code == 'AO' and partner.vat:
                nif = re.sub(r'\s|-', '', partner.vat)
                if not nif.isdigit() or len(nif) != 9:
                    raise ValidationError("O NIF angolano deve conter exatamente 9 dígitos numéricos.")
