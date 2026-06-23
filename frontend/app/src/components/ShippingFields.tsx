import type { LineItem, ShippingDocument } from "@/lib/api";

interface ShippingFieldsProps {
  data: ShippingDocument;
}

function Field({
  label,
  value,
}: {
  label: string;
  value: string | number | null | undefined;
}) {
  const display =
    value === null || value === undefined || value === ""
      ? "—"
      : String(value);

  return (
    <div className="rounded-lg border border-slate-200 bg-slate-50 px-4 py-3">
      <dt className="text-xs font-medium uppercase tracking-wide text-slate-500">
        {label}
      </dt>
      <dd className="mt-1 whitespace-pre-wrap text-sm text-slate-900">
        {display}
      </dd>
    </div>
  );
}

function formatMoney(value: number | null | undefined) {
  if (value === null || value === undefined) return "—";
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
  }).format(value);
}

function LineItemsTable({ items }: { items: LineItem[] }) {
  if (!items.length) {
    return (
      <p className="text-sm text-slate-500">No line items extracted.</p>
    );
  }

  return (
    <div className="overflow-x-auto rounded-lg border border-slate-200">
      <table className="min-w-full divide-y divide-slate-200 text-sm">
        <thead className="bg-slate-50">
          <tr>
            <th className="px-4 py-2 text-left font-medium text-slate-600">
              Qty
            </th>
            <th className="px-4 py-2 text-left font-medium text-slate-600">
              Description
            </th>
            <th className="px-4 py-2 text-left font-medium text-slate-600">
              Value
            </th>
            <th className="px-4 py-2 text-left font-medium text-slate-600">
              HTS Code
            </th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100 bg-white">
          {items.map((item, index) => (
            <tr key={index}>
              <td className="px-4 py-2 text-slate-800">
                {item.quantity ?? "—"}
              </td>
              <td className="px-4 py-2 text-slate-800">
                {item.description ?? "—"}
              </td>
              <td className="px-4 py-2 text-slate-800">
                {formatMoney(item.value)}
              </td>
              <td className="px-4 py-2 text-slate-800">
                {item.hts_code ?? "—"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function ShippingFields({ data }: ShippingFieldsProps) {
  return (
    <div className="space-y-6">
      <dl className="grid gap-3 sm:grid-cols-2">
        <Field label="Bill of Lading #" value={data.bill_of_lading_number} />
        <Field label="Invoice #" value={data.invoice_number} />
        <Field label="Shipper Name" value={data.shipper_name} />
        <Field label="Shipper Address" value={data.shipper_address} />
        <Field label="Consignee Name" value={data.consignee_name} />
        <Field label="Consignee Address" value={data.consignee_address} />
        <Field
          label="Total Value of Goods"
          value={formatMoney(data.total_value_of_goods)}
        />
      </dl>

      <div>
        <h3 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-600">
          Line Items
        </h3>
        <LineItemsTable items={data.line_items ?? []} />
      </div>
    </div>
  );
}
