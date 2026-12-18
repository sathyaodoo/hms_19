import { Component } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

export class PainScaleField extends Component {
    static template = "santhigiri_hms.PainScaleField";
    static props = { ...standardFieldProps };

    get options() {
        return this.props.record.fields[this.props.name].selection;
    }

    get value() {
        return this.props.record.data[this.props.name];
    }

    select(value) {
        if (!this.props.readonly) {
            this.props.record.update({ [this.props.name]: value === this.value ? false : value });
        }
    }
}

registry.category("fields").add("pain_scale", {
    component: PainScaleField,
    supportedTypes: ["selection"],
});
