import base64
import io

import xlsxwriter

from odoo import api, fields, models
from odoo.exceptions import UserError


def _css(fmt):
    css = ['border:%s' % ('0' if any(k in fmt for k in ('border', 'left')) else 'none !important'), 'vertical-align:middle', 'white-space:pre-line', 'padding:1pt 3pt', 'overflow:hidden',
           'font-size:%spt' % fmt.get('font_size', 11), 'text-align:%s' % fmt.get('align', 'center')]
    if fmt.get('bold'):
        css.append('font-weight:bold')
    if fmt.get('italic'):
        css.append('font-style:italic')
    if fmt.get('font_color'):
        css.append('color:%s' % fmt['font_color'])
    if fmt.get('bg_color'):
        css.append('background-color:%s' % fmt['bg_color'])
    for side in ('left', 'right', 'top', 'bottom'):
        width = fmt.get(side, fmt.get('border'))
        if width:
            css.append('border-%s:%spx solid %s' % (side, width, fmt.get(side + '_color', fmt.get('border_color'))))
    return ';'.join(css)


class ResPartner(models.Model):
    _inherit = 'res.partner'

    annual_no = fields.Char(string='Annual No.', readonly=True, copy=False, index=True)

    def _set_annual_no(self):
        for partner in self.filtered(lambda p: not p.annual_no and not p.is_company
                                     and p.patient_seq not in (False, 'New', 'Employee', 'User')):
            partner.annual_no = self.env['ir.sequence'].next_by_code('santhigiri.annual.no')

    def _strip_annual_no_year(self):
        for partner in self:
            partner.annual_no = partner.annual_no.split('/')[0]

    @api.model_create_multi
    def create(self, vals_list):
        partners = super().create(vals_list)
        partners._set_annual_no()
        return partners


class HospitalOutpatient(models.Model):
    _inherit = 'hospital.outpatient'

    annual_no = fields.Char(related='patient_id.annual_no', string='Annual No.')

    @api.onchange('patient_id')
    def _onchange_patient_id_fetch_all(self):
        res = super()._onchange_patient_id_fetch_all()
        if self.patient_id:
            self.uhid_no = self.patient_id.uhid_no or ''
        return res

    def _sync_uhid_no(self):
        for rec in self.filtered(lambda r: r.patient_id.uhid_no and r.uhid_no != r.patient_id.uhid_no):
            rec.uhid_no = rec.patient_id.uhid_no

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records.patient_id.sudo()._set_annual_no()
        records._sync_uhid_no()
        return records


class HospitalInpatient(models.Model):
    _inherit = 'hospital.inpatient'

    annual_no = fields.Char(related='patient_id.annual_no', string='Annual No.')
    dip_no = fields.Char(string='DIP No.', readonly=True, copy=False, index=True)
    diagnosis = fields.Char(string='Diagnosis', compute='_compute_diagnosis')

    @api.depends('ip_diagnosis_ids.name')
    def _compute_diagnosis(self):
        for rec in self:
            rec.diagnosis = ', '.join(rec.ip_diagnosis_ids.mapped('name'))

    def _set_dip_no(self):
        for rec in self.filtered(lambda r: r.department_id and not r.dip_no):
            dept = rec.department_id
            code = (dept.code or '').strip().upper() or self.env['hospital.outpatient']._get_department_code(dept.name)
            numbers = [int(n.split('/')[0]) for n in self.sudo().search(
                [('dip_no', '=like', '%/' + code)]).mapped('dip_no') if n.split('/')[0].isdigit()]
            rec.dip_no = '%s/%s' % (max(numbers, default=0) + 1, code)

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records._set_dip_no()
        records.patient_id.sudo()._set_annual_no()
        return records

    def write(self, vals):
        res = super().write(vals)
        self._set_dip_no()
        return res


class HospitalRegisterWizard(models.TransientModel):
    _name = 'hospital.register.wizard'
    _description = 'Hospital Register'

    register_type = fields.Selection([
        ('central_op', 'Central OP Register'),
        ('dept_op', 'Department OP Register'),
        ('central_ip', 'Central IP Register'),
        ('dept_ip', 'Department IP Register'),
    ], string='Register', required=True, default='central_op')
    date_from = fields.Date(string='From Date', required=True, default=fields.Date.context_today)
    date_to = fields.Date(string='To Date', required=True, default=fields.Date.context_today)
    department_id = fields.Many2one('hospital.department', string='Department')

    def _get_register(self):
        self.ensure_one()
        if self.date_from > self.date_to:
            raise UserError('From Date cannot be after To Date.')
        is_op = self.register_type in ('central_op', 'dept_op')
        date_field = 'op_date' if is_op else 'hosp_date'
        domain = [(date_field, '>=', self.date_from), (date_field, '<=', self.date_to),
                  ('state', '!=', 'cancel' if is_op else 'draft')]
        if self.register_type in ('dept_op', 'dept_ip'):
            domain.append(('department_id', '=', self.department_id.id))
        records = self.env['hospital.outpatient' if is_op else 'hospital.inpatient'].search(
            domain, order='%s, id' % date_field)
        if not records:
            raise UserError('No records found for this period.')

        gender = dict(self.env['res.partner']._fields['gender'].selection)
        visit = dict(self.env['hospital.outpatient']._fields['visit_type'].selection)
        period = '%s to %s' % (self.date_from.strftime('%d-%m-%Y'), self.date_to.strftime('%d-%m-%Y'))
        dept = self.department_id.name
        summary = []

        def address(partner):
            return ', '.join(line for line in partner._display_address(without_company=True).split('\n') if line.strip())

        if self.register_type == 'central_op':
            title = 'Central OP Register - %s' % period
            headers = ['Sl No.', 'Annual No.', 'ID Number', 'OP Number', 'Dept OP Number', 'Visit Type',
                       'Name', 'Gender', 'Age', 'Address', 'Department', 'Doctor']
            rows = [[i, r.annual_no or '', r.uhid_no or '', r.cop_no or '', r.dop_no or '',
                     visit.get(r.visit_type, ''), r.patient_id.name, gender.get(r.patient_gender, ''),
                     r.patient_age or '', address(r.patient_id), r.department_id.name or '',
                     r.doctor_id.doctor_id.name or ''] for i, r in enumerate(records, 1)]
            counts = {}
            for r in records:
                key = (r.department_id.name or '', r.doctor_id.doctor_id.name or '')
                counts[key] = counts.get(key, 0) + 1
            summary.append((['Department', 'Doctor', 'Patient Count'],
                            [[d, doc, c] for (d, doc), c in counts.items()] + [['Total', '', len(records)]]))
            genders = {}
            for r in records:
                label = gender.get(r.patient_gender, 'Not Set')
                genders[label] = genders.get(label, 0) + 1
            summary.append((['Gender', 'Count'], [[g, c] for g, c in genders.items()]))
        elif self.register_type == 'dept_op':
            title = '%s OP Register - %s' % (dept, period)
            headers = ['Sl. No', 'Annual No', 'ID Number', 'OP Number', 'Dept. OP Number', 'Visit Type',
                       'Name', 'Age', 'Gender', 'Diagnosis', 'Prescription / Advice', 'Doctor']
            rows = [[i, r.annual_no or '', r.uhid_no or '', r.cop_no or '', r.dop_no or '',
                     visit.get(r.visit_type, ''), r.patient_id.name, r.patient_age or '',
                     gender.get(r.patient_gender, ''),
                     ', '.join(r.diagnosis_ids.mapped('name')) or r.provisional_diagnosis or '',
                     '\n'.join(r.prescription_ids.mapped('medicine_id.name') + r.advice_ids.mapped('name')),
                     r.doctor_id.doctor_id.name or ''] for i, r in enumerate(records, 1)]
        else:
            sex = {'male': 'M', 'female': 'F', 'other': 'Other'}
            if self.register_type == 'central_ip':
                title = 'Patient Register - %s' % period
            else:
                title = 'DIP Register - %s - %s' % (dept, period)
            headers = ['Sl.\nNo.', 'Annual No.', 'ID No.',
                       'CIP NO' if self.register_type == 'central_ip' else 'DIP NO',
                       'Name & Address of the Patient', 'Age', 'Sex', 'Department', 'DOA', 'DOD',
                       'Diagnosis', 'Consultant Doctor']
            rows = [[i, r.annual_no or '', r.uhid_no or '',
                     (r.name if self.register_type == 'central_ip' else r.dip_no) or '',
                     '\n'.join(filter(None, [r.patient_id.name, address(r.patient_id)])), r.patient_age or '',
                     sex.get(r.patient_gender, ''), r.department_id.name or '',
                     r.hosp_date.strftime('%d-%m-%Y') if r.hosp_date else '',
                     r.discharge_date.strftime('%d-%m-%Y') if r.discharge_date else '',
                     r.diagnosis, r.attending_doctor_id.name or ''] for i, r in enumerate(records, 1)]
        return title, headers, rows, summary

    def _get_register_style(self):
        period = '%s to %s' % (self.date_from.strftime('%d-%m-%Y'), self.date_to.strftime('%d-%m-%Y'))
        if self.register_type == 'central_op':
            border = {'border': 1, 'border_color': '#CBD5E0'}
            return {
                'sheet': 'OP Register', 'widths': [8, 12, 8.43, 8.43, 15, 12, 18, 10, 18, 22, 26, 20],
                'banner': [
                    (24, [{'text': 'Santhigiri Ayurveda Medical College & Hospital', 'cols': 12,
                           'fmt': {'bold': True, 'font_size': 14, 'font_color': '#1F4E5F'}}]),
                    (15.75, [{'text': 'Olasseri, Palakkad - 678551 | Landline: 0491-2574343, 2574574 | '
                                      'Mobile: 8593031122 | Email: santhigirisamch@gmail.com', 'cols': 12,
                              'fmt': {'font_size': 9, 'font_color': '#4A5568'}}]),
                    (19.5, [{'text': 'Central OP Register \u2014 %s' % period, 'cols': 12,
                             'fmt': {'bold': True, 'font_size': 11, 'font_color': '#1F4E5F'}}]),
                ],
                'spacer': 7.5, 'head_height': 25.5, 'row_height': 21.75,
                'head': dict(border, bold=True, font_size=10, font_color='#FFFFFF', bg_color='#1F4E5F', text_wrap=True),
                'body': dict(border, font_size=10, font_color='#1A202C'),
                'zebra': ('#FFFFFF', '#F4F7F8'), 'left': (6, 8, 9, 10, 11),
                'landscape': True, 'fit': False, 'margins': (0.75, 0.75, 1, 1),
                'summary_title': 'OP Register Summary (%s)' % period,
                'summary_title_fmt': {'bold': True, 'font_size': 14, 'font_color': '#1F4E5F', 'align': 'left'},
                'total': {'bold': True, 'font_color': '#1F4E5F', 'bg_color': '#D9E6EA'},
            }
        if self.register_type == 'dept_op':
            border = {'border': 1, 'border_color': '#CCCCCC'}
            return {
                'sheet': '%s OP Register' % self.department_id.name,
                'widths': [8, 12, 12, 12, 16, 12, 16, 16, 10, 14, 58, 12],
                'banner': [
                    (28, [{'text': 'Santhigiri Ayurveda Medical College & Hospital', 'cols': 12,
                           'fmt': {'bold': True, 'font_size': 14, 'font_color': '#FFFFFF', 'bg_color': '#1E3A46'}}]),
                    (20, [{'text': 'Olasseri, Palakkad- 678551  |  Landline: 0491-2574343, 2574574  |  '
                                   'Mobile: 8593031122  |  Email: santhigirisamch@gmail.com', 'cols': 12,
                           'fmt': {'italic': True, 'font_size': 10, 'font_color': '#333333', 'bg_color': '#EBF2F5'}}]),
                    (24, [{'text': '%s OP Register' % self.department_id.name, 'cols': 12,
                           'fmt': {'bold': True, 'font_size': 12, 'font_color': '#1E3A46', 'bg_color': '#EBF2F5'}}]),
                ],
                'spacer': 8, 'head_height': 30, 'row_height': 15,
                'head': dict(border, bold=True, font_size=11, font_color='#FFFFFF', bg_color='#2B4C59', text_wrap=True),
                'body': dict(border, font_size=11),
                'zebra': ('#FFFFFF', '#FFFFFF'), 'left': (6, 9, 10, 11),
                'landscape': False, 'fit': False, 'margins': (0.75, 0.75, 1, 1),
            }
        if self.register_type == 'dept_ip':
            return {
                'sheet': 'DIP Register - %s' % self.department_id.name,
                'widths': [7, 12, 12, 12, 34, 7, 7, 14, 12, 12, 22, 18],
                'banner': [
                    (28, [{'text': 'Santhigiri Ayurveda Medical College Hospital', 'cols': 10,
                           'fmt': {'bold': True, 'font_size': 16, 'font_color': '#1F3A3A'}},
                          {'text': (self.department_id.name or '').upper(), 'cols': 2, 'rows': 2,
                           'fmt': {'bold': True, 'font_size': 12, 'font_color': '#2F4F4F', 'bg_color': '#E8EFEF',
                                   'border': 1, 'border_color': '#404040'}}]),
                    (20, [{'text': 'Olassery. P.O., Kodumba, Palakkad - 678 551', 'cols': 10,
                           'fmt': {'font_size': 11, 'font_color': '#333333'}}]),
                ],
                'spacer': 8, 'head_height': 34, 'row_height': 24,
                'head': {'bold': True, 'font_size': 10, 'font_color': '#FFFFFF', 'bg_color': '#2F4F4F', 'text_wrap': True,
                         'left': 1, 'right': 1, 'left_color': '#404040', 'right_color': '#404040',
                         'top': 2, 'bottom': 2, 'top_color': '#2F4F4F', 'bottom_color': '#2F4F4F'},
                'body': {'font_size': 10, 'font_color': '#222222', 'border': 1, 'border_color': '#BFBFBF'},
                'zebra': ('#FFFFFF', '#F7FAFA'), 'left': (4, 7, 10, 11),
                'landscape': True, 'fit': True, 'margins': (0.75, 0.75, 1, 1),
            }
        return {
            'sheet': 'Patient Register', 'widths': [6, 12, 11, 10, 34, 6, 6, 15, 11, 11, 20, 19],
            'banner': [
                (28, [{'text': 'Santhigiri Ayurveda Medical College Hospital', 'cols': 12,
                       'fmt': {'bold': True, 'font_size': 16, 'font_color': '#1F3864', 'text_wrap': True}}]),
                (20, [{'text': 'Olassery. P.O., Kodumba, Palakkad - 678 551', 'cols': 12,
                       'fmt': {'bold': True, 'font_size': 12, 'font_color': '#2F5597', 'text_wrap': True}}]),
            ],
            'spacer': 8, 'head_height': 30, 'row_height': 22,
            'head': {'bold': True, 'font_size': 10, 'font_color': '#FFFFFF', 'bg_color': '#2F5597', 'text_wrap': True,
                     'left': 1, 'right': 1, 'left_color': '#444444', 'right_color': '#444444',
                     'top': 2, 'bottom': 2, 'top_color': '#1F3864', 'bottom_color': '#1F3864'},
            'body': {'font_size': 10, 'font_color': '#000000', 'text_wrap': True, 'border': 1, 'border_color': '#444444'},
            'zebra': ('#FFFFFF', '#F2F5FA'), 'left': (4, 10, 11),
            'landscape': True, 'fit': True, 'margins': (0.25, 0.25, 0.35, 0.35),
        }

    def _body_fmt(self, style, col, index):
        fmt = dict(style['body'], bg_color=style['zebra'][index % 2], text_wrap=True)
        if col in style['left']:
            fmt['align'] = 'left'
        return fmt

    def _get_print_values(self):
        title, headers, rows, summary = self._get_register()
        style = self._get_register_style()
        total = sum(style['widths'])
        values = {
            'docs': self,
            'widths': [w * 100 / total for w in style['widths']],
            'banner': [{'height': height, 'cells': [dict(c, css=_css(c['fmt'])) for c in cells]}
                       for height, cells in style['banner']],
            'spacer': style['spacer'],
            'head_height': style['head_height'],
            'head': [(h, _css(style['head'])) for h in headers],
            'row_height': style['row_height'],
            'body': [[(v, _css(self._body_fmt(style, col, index))) for col, v in enumerate(row)]
                     for index, row in enumerate(rows)],
            'summary': False,
        }
        if summary:
            tables = []
            for table_headers, table_rows in summary:
                last = len(table_headers) - 1
                tables.append({
                    'widths': [28 * 5.25, 20 * 5.25, 15 * 5.25][:last + 1],
                    'head': [(h, _css(dict(style['head'], align='center' if col == last else 'left')))
                             for col, h in enumerate(table_headers)],
                    'rows': [[(v, _css(dict(style['body'], align='center' if col == last else 'left',
                                            **(style['total'] if row[0] == 'Total' else
                                               {'bg_color': style['zebra'][index % 2]}))))
                              for col, v in enumerate(row)] for index, row in enumerate(table_rows)],
                })
            values['summary'] = {'title': style['summary_title'], 'title_css': _css(style['summary_title_fmt']),
                                 'tables': tables}
        return values

    def action_print(self):
        self._get_register()
        return self.env.ref('santhigiri_hms.action_report_hospital_register').report_action(self)

    def action_export_excel(self):
        title, headers, rows, summary = self._get_register()
        style = self._get_register_style()
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})

        def fmt(*parts):
            props = {'font_name': 'Calibri', 'align': 'center', 'valign': 'vcenter'}
            for part in parts:
                props.update(part)
            return workbook.add_format(props)

        sheet = workbook.add_worksheet(style['sheet'][:31])
        for col, width in enumerate(style['widths']):
            sheet.set_column(col, col, width)
        line = 0
        for height, cells in style['banner']:
            sheet.set_row(line, height)
            col = 0
            for cell in cells:
                sheet.merge_range(line, col, line + cell.get('rows', 1) - 1, col + cell['cols'] - 1,
                                  cell['text'], fmt(cell['fmt']))
                col += cell['cols']
            line += 1
        sheet.set_row(line, style['spacer'])
        line += 1
        sheet.set_row(line, style['head_height'])
        sheet.write_row(line, 0, headers, fmt(style['head']))
        sheet.freeze_panes(line + 1, 0)
        body = [[fmt(self._body_fmt(style, col, index)) for col in range(len(headers))] for index in (0, 1)]
        for index, values in enumerate(rows):
            line += 1
            lines = max(sum(-(-len(part) // int(width)) or 1 for part in str(v).split('\n'))
                        for v, width in zip(values, style['widths']))
            sheet.set_row(line, max(style['row_height'], 14 * lines))
            for col, value in enumerate(values):
                sheet.write(line, col, value, body[index % 2][col])
        if style['landscape']:
            sheet.set_landscape()
        sheet.set_paper(9)
        sheet.set_margins(*style['margins'])
        if style['fit']:
            sheet.fit_to_pages(1, 0)
        if summary:
            sheet = workbook.add_worksheet('Summary')
            for col, width in enumerate((28, 20, 15)):
                sheet.set_column(col, col, width)
            sheet.write(0, 0, style['summary_title'], fmt(style['summary_title_fmt']))
            line = 2
            for table_headers, table_rows in summary:
                last = len(table_headers) - 1
                for col, value in enumerate(table_headers):
                    sheet.write(line, col, value, fmt(style['head'], {'align': 'center' if col == last else 'left'}))
                for index, values in enumerate(table_rows):
                    line += 1
                    extra = style['total'] if values[0] == 'Total' else {'bg_color': style['zebra'][index % 2]}
                    for col, value in enumerate(values):
                        sheet.write(line, col, value, fmt(style['body'], extra,
                                                          {'align': 'center' if col == last else 'left'}))
                line += 3
            sheet.set_landscape()
            sheet.set_margins(0.75, 0.75, 1, 1)
        workbook.close()
        attachment = self.env['ir.attachment'].create({
            'name': '%s.xlsx' % title.replace('/', '-'),
            'datas': base64.b64encode(output.getvalue()),
            'res_model': self._name,
            'res_id': self.id,
        })
        return {'type': 'ir.actions.act_url', 'url': '/web/content/%s?download=true' % attachment.id,
                'target': 'self'}


class ReportHospitalRegister(models.AbstractModel):
    _name = 'report.santhigiri_hms.report_hospital_register'
    _description = 'Hospital Register Report'

    def _get_report_values(self, docids, data=None):
        return self.env['hospital.register.wizard'].browse(docids)._get_print_values()
