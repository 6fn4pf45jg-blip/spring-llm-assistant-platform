import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { EmptyState, ErrorState, LoadingState } from "@/components/states";
import { useApi } from "@/hooks/useApi";
import { api } from "@/services/api";
import type { KnowledgeDocument } from "@/types/api";

export function KnowledgePage() {
  const { data, error, loading, reload } = useApi<{ items: KnowledgeDocument[] }>(
    () => api.get("/api/documents"),
    [],
  );
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [preview, setPreview] = useState<KnowledgeDocument | null>(null);

  async function onUpload(file: File) {
    setBusy(true);
    setMessage(null);
    try {
      await api.upload("/api/documents", file);
      await reload();
    } catch (err) {
      setMessage((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function onIndex() {
    setBusy(true);
    setMessage(null);
    try {
      const result = await api.post<{ indexed_chunks: number }>("/api/documents/index");
      setMessage(`Проиндексировано фрагментов: ${result.indexed_chunks}`);
      await reload();
    } catch (err) {
      setMessage((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function onDelete(id: number) {
    setBusy(true);
    setMessage(null);
    try {
      await api.delete(`/api/documents/${id}`);
      await reload();
    } catch (err) {
      setMessage((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function onPreview(id: number) {
    const doc = await api.get<KnowledgeDocument>(`/api/documents/${id}`);
    setPreview(doc);
  }

  if (loading) return <LoadingState />;
  if (error) return <ErrorState message={error} />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
        <div>
          <h2 className="text-2xl font-semibold">База знаний</h2>
          <p className="text-sm text-muted">PDF, DOCX и TXT. Статусы берутся из фактической индексации.</p>
        </div>
        <div className="flex gap-2">
          <label className="inline-flex cursor-pointer items-center rounded-lg border border-line px-3 py-2 text-sm">
            Загрузить
            <input
              type="file"
              accept=".pdf,.docx,.txt"
              className="hidden"
              onChange={(e) => e.target.files && onUpload(e.target.files[0])}
            />
          </label>
          <Button onClick={onIndex} disabled={busy}>Индексировать</Button>
        </div>
      </div>
      {message && <p className="text-sm text-muted">{message}</p>}
      {!data?.items.length ? (
        <EmptyState title="Документов нет" text="Загрузите файл или проиндексируйте учебный FAQ." />
      ) : (
        <div className="space-y-3">
          {data.items.map((item) => (
            <Card key={item.id} className="flex flex-col gap-3 p-4 md:flex-row md:items-center md:justify-between">
              <div>
                <p className="font-medium">{item.name}</p>
                <p className="text-sm text-muted">
                  {item.format.toUpperCase()} · {item.status} · фрагментов: {item.chunk_count}
                </p>
              </div>
              <div className="flex gap-2">
                <Button variant="outline" onClick={() => onPreview(item.id)}>Текст</Button>
                <Button variant="danger" onClick={() => onDelete(item.id)} disabled={busy}>Удалить</Button>
              </div>
            </Card>
          ))}
        </div>
      )}
      {preview && (
        <Card className="p-5">
          <p className="font-medium">{preview.name}</p>
          <pre className="mt-3 max-h-80 overflow-auto whitespace-pre-wrap text-sm text-muted">
            {preview.extracted_text || "Текст не извлечён"}
          </pre>
        </Card>
      )}
    </div>
  );
}
