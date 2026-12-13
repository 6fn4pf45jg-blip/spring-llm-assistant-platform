export type ComponentStatus = {
  ok: boolean;
  detail?: string;
  documents?: number;
  provider?: string;
  mode?: string;
};

export type DashboardData = {
  processed_queries: number;
  knowledge_documents: number;
  indexed_chunks: number;
  average_latency_ms: number | null;
  success_rate: number | null;
  active_model: string;
  requests_over_time: { date: string; count: number }[];
  recent_queries: {
    id: number;
    created_at: string;
    question: string;
    model: string;
    latency_ms: number;
    success: boolean;
  }[];
  components: Record<string, ComponentStatus>;
};

export type AskResponse = {
  answer: string;
  sources: {
    document_id: string;
    source: string;
    text: string;
    rrf_score?: number;
    score?: number;
  }[];
  selected_model: string;
  provider: string;
  route_reason: string;
  query_type: string;
  retrieval_count: number;
  latency_ms: number;
  retrieval_only: boolean;
};

export type KnowledgeDocument = {
  id: number;
  name: string;
  format: string;
  uploaded_at: string;
  status: string;
  chunk_count: number;
  source_kind: string;
  extracted_text?: string;
};

export type ApiError = {
  detail?: string;
};
