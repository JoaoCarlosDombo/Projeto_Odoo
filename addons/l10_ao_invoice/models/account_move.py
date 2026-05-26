import requests
import json
import logging
from odoo import models, fields, api
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

class AccountMove(models.Model):
    _inherit = 'account.move'

    api_invoice_id = fields.Char(string="ID da API Fiscal", readonly=True, copy=False)
    api_fiscal_status = fields.Selection([
        ('draft', 'Não Enviado'),
        ('sent', 'Enviado e Certificado'),
        ('error', 'Erro na Validação')
    ], string="Estado Fiscal AGT", default='draft', readonly=True, copy=False)
    api_error_message = fields.Text(string="Mensagem de Erro API", readonly=True, copy=False)
    agt_jws_signature = fields.Text(string="Assinatura Legal da Fatura", readonly=True, copy=False)

    def action_post(self):
        # 1. Executa validação de numeração oficial interna do Odoo primeiro
        res = super(AccountMove, self).action_post()
        
        for move in self:
            if move.move_type in ['out_invoice', 'out_refund'] and move.company_id.country_id.code == 'AO':
                # Executa chamada de envio automático na validação
                move._send_to_fiscal_api()
        return res

    def action_retry_api_send(self):
        """ Acionado pelo botão manual caso ocorra falha de rede ou dados """
        for move in self:
            if move.api_fiscal_status != 'sent':
                move._send_to_fiscal_api()
        return True

    def _send_to_fiscal_api(self):
        self.ensure_one()
        
        # Recuperar parâmetros dinâmicos globais
        get_param = self.env['ir.config_parameter'].sudo().get_param
        api_url = get_param('l10n_ao_api.url', '').strip()
        api_token = get_param('l10n_ao_api.token', '').strip().replace('\n', '').replace('\r', '')

        # Se a API não está configurada, apenas registrar sem erro
        if not api_url or not api_token or api_token == 'SUBSTITUA_PELO_SEU_BEARER_TOKEN_AQUI':
            _logger.warning(f"API Fiscal não configurada para fatura {self.name}. Configure 'l10n_ao_api.url' e 'l10n_ao_api.token' nos Parâmetros de Sistema.")
            self.write({
                'api_fiscal_status': 'draft',
                'api_error_message': 'API Fiscal não configurada. Configure os parâmetros l10n_ao_api.url e l10n_ao_api.token nos Parâmetros de Sistema.'
            })
            return

        # Construir array de linhas mapeando impostos e isenções AGT
        invoice_lines = []
        for line in self.invoice_line_ids:
            if line.display_type:
                continue
                
            # Extrair metadados fiscais da linha
            tax = line.tax_ids[0] if line.tax_ids else False
            tax_rate = tax.amount if tax else 0.0
            tax_type = tax.agt_tax_type if tax else 'NS'
            tax_code = tax.agt_tax_code if tax else 'ISE'
            exemption_reason = tax.agt_exemption_reason_code if tax else 'M10'

            line_data = {
                "product_code": line.product_id.default_code or f"PROD-{line.product_id.id}",
                "description": line.name,
                "quantity": line.quantity,
                "unit_price": line.price_unit,
                "discount_percentage": line.discount,
                "tax": {
                    "rate": tax_rate,
                    "type": tax_type,
                    "code": tax_code
                }
            }
            
            # Condição obrigatória exigida na estrutura SAF-T e APIs em Angola
            if tax_code == 'ISE' or tax_rate == 0.0:
                line_data["tax"]["exemption_reason_code"] = exemption_reason

            invoice_lines.append(line_data)

        # Montar Payload Final
        payload = {
            "invoice_number": self.name,
            "invoice_date": self.invoice_date.strftime('%Y-%m-%d'),
            "move_type": "FT" if self.move_type == 'out_invoice' else "NC",
            "customer": {
                "name": self.partner_id.name,
                "nif": self.partner_id.vat or "999999999",
                "email": self.partner_id.email or ""
            },
            "items": invoice_lines,
            "totals": {
                "net_total": self.amount_untaxed,
                "tax_payable": self.amount_tax,
                "gross_total": self.amount_total
            }
        }

        headers = {
            "Authorization": f"Bearer {api_token}" if not api_token.startswith("Bearer") else api_token,
            "Content-Type": "application/json",
            "X-Company-NIF": self.company_id.vat or "",  # Algumas APIs exigem o NIF do emissor no header
            "Accept": "application/json"
        }

        try:
            response = requests.post(api_url, data=json.dumps(payload), headers=headers, timeout=10)
            
            if response.status_code in [200, 201]:
                response_data = response.json()
                self.write({
                    'api_invoice_id': response_data.get('id') or response_data.get('invoice_id'),
                    'agt_jws_signature': response_data.get('signature') or response_data.get('hash'),
                    'api_fiscal_status': 'sent',
                    'api_error_message': False
                })
            elif response.status_code == 401:
                self.write({
                    'api_fiscal_status': 'error',
                    'api_error_message': f"Erro 401 - Não autorizado. Verifique o token de autenticação da API Fiscal nos Parâmetros de Sistema (l10n_ao_api.token)."
                })
            else:
                self.write({
                    'api_fiscal_status': 'error',
                    'api_error_message': f"Código HTTP {response.status_code}: {response.text}"
                })
                
        except requests.exceptions.RequestException as e:
            self.write({
                'api_fiscal_status': 'error',
                'api_error_message': f"Falha crítica de comunicação na infraestrutura: {str(e)}"
            })