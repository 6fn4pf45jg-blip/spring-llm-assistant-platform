import { FormEvent, useState } from "react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Input, Label } from "@/components/ui/Field";
import { EmptyState, ErrorState, LoadingState } from "@/components/states";
import { useApi } from "@/hooks/useApi";
import { api } from "@/services/api";

type LoraData = {
  gpu_available: boolean;
  training_note: string;
  checkpoints: string[];
  logs: string[];
  experiments: {
    id: number;
    name: string;
    base_model: string;
    dataset: string;
    epochs: number;
    batch_size: number;
    learning_rate: number;
    status: string;
    note: string;
  }[];
};

export function LoraPage() {
  const { data, error, loading, reload } = useApi<LoraData>(() => api.get("/api/lora"), []);
  const [form, setForm] = useState({
    name: "support-adapter",
    base_model: "Qwen/Qwen2.5-0.5B",
    dataset: "Abirate/english_quotes",
    epochs: 1,
    batch_size: 1,
    learning_rate: 0.0002,
  });

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    await api.post("/api/lora/experiments", form);
    await reload();
  }

  if (loading) return <LoadingState />;
  if (error) return <ErrorState message={error} />;
  if (!data) return null;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-semibold">LoRA / Fine-tuning</h2>
        <p className="text-sm text-muted">{data.training_note}</p>
      </div>
      <Card className="p-5">
        <p className="text-sm">Ускоритель: {data.gpu_available ? "обнаружен" : "не обнаружен"}</p>
        <form onSubmit={onSubmit} className="mt-4 grid gap-3 md:grid-cols-2">
          <div>
            <Label>Название</Label>
            <Input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          </div>
          <div>
            <Label>Модель</Label>
            <Input value={form.base_model} onChange={(e) => setForm({ ...form, base_model: e.target.value })} />
          </div>
          <div>
            <Label>Dataset</Label>
            <Input value={form.dataset} onChange={(e) => setForm({ ...form, dataset: e.target.value })} />
          </div>
          <div>
            <Label>Epochs</Label>
            <Input type="number" value={form.epochs} onChange={(e) => setForm({ ...form, epochs: Number(e.target.value) })} />
          </div>
          <div>
            <Label>Batch size</Label>
            <Input type="number" value={form.batch_size} onChange={(e) => setForm({ ...form, batch_size: Number(e.target.value) })} />
          </div>
          <div>
            <Label>Learning rate</Label>
            <Input type="number" step="0.0001" value={form.learning_rate} onChange={(e) => setForm({ ...form, learning_rate: Number(e.target.value) })} />
          </div>
          <div className="md:col-span-2">
            <Button type="submit">Сохранить эксперимент</Button>
          </div>
        </form>
      </Card>
      <Card className="p-5">
        <p className="font-medium">История экспериментов</p>
        {data.experiments.length === 0 ? (
          <div className="mt-4"><EmptyState title="Экспериментов нет" text="Сохраните конфигурацию, обучение запускается скриптом." /></div>
        ) : (
          <div className="mt-4 space-y-3">
            {data.experiments.map((item) => (
              <div key={item.id} className="rounded-xl border border-line p-3 text-sm">
                <p className="font-medium">{item.name} · {item.status}</p>
                <p className="text-muted">{item.base_model} · {item.dataset} · epochs {item.epochs}</p>
                <p className="mt-1 text-muted">{item.note}</p>
              </div>
            ))}
          </div>
        )}
      </Card>
      <div className="grid gap-4 md:grid-cols-2">
        <Card className="p-5">
          <p className="font-medium">Checkpoints</p>
          {data.checkpoints.length ? (
            <ul className="mt-3 list-disc pl-5 text-sm">{data.checkpoints.map((item) => <li key={item}>{item}</li>)}</ul>
          ) : (
            <p className="mt-3 text-sm text-muted">Сохранённых адаптеров нет.</p>
          )}
        </Card>
        <Card className="p-5">
          <p className="font-medium">Логи</p>
          {data.logs.length ? (
            <pre className="mt-3 max-h-64 overflow-auto text-xs">{data.logs.join("\n")}</pre>
          ) : (
            <p className="mt-3 text-sm text-muted">Логи появятся после запуска scripts/train_lora.py.</p>
          )}
        </Card>
      </div>
    </div>
  );
}
