export type Role = 'employee' | 'manager' | 'it_admin' | 'hr_admin' | 'super_admin';

export interface Employee {
  id: string;
  org_id: string;
  employee_code: string;
  email: string;
  full_name: string;
  department: string;
  title: string;
  role: Role;
  is_active: boolean;
  created_at: string;
}

export interface Citation {
  document_id: string;
  document_title: string;
  category: string;
  source_filename: string;
  score: number;
  excerpt: string;
}

export interface AgentQueryResponse {
  request_id: string;
  trace_id: string;
  intent: string;
  department: string;
  status: 'completed' | 'pending_approval' | 'blocked' | 'failed';
  response_text: string;
  citations: Citation[];
  tool_used?: string | null;
  ticket_number?: string | null;
  approval_id?: string | null;
  latency_ms: number;
}

export interface AIRequestItem {
  id: string;
  employee_id: string;
  query: string;
  intent: string;
  department: string;
  status: string;
  response_text: string;
  citations_json: Citation[];
  tool_used?: string | null;
  approval_id?: string | null;
  latency_ms: number;
  token_usage: number;
  trace_id: string;
  error_message?: string | null;
  created_at: string;
}

export interface DocumentItem {
  id: string;
  title: string;
  category: string;
  department: string;
  source_filename: string;
  file_type: string;
  chunk_count: number;
  is_active: boolean;
  created_at: string;
}

export interface SupportTicket {
  id: string;
  ticket_number: string;
  requester_id: string;
  category: string;
  priority: 'low' | 'medium' | 'high' | 'critical';
  status: 'open' | 'in_progress' | 'resolved' | 'closed';
  subject: string;
  description: string;
  assigned_department: string;
  created_at: string;
  updated_at: string;
}

export interface ApprovalItem {
  id: string;
  requester_id: string;
  ai_request_id?: string | null;
  operation_type: string;
  resource_name: string;
  justification: string;
  payload_json: Record<string, unknown>;
  status: 'pending' | 'approved' | 'rejected' | 'expired' | 'executed';
  required_role: string;
  reviewed_by?: string | null;
  review_note?: string | null;
  expires_at: string;
  reviewed_at?: string | null;
  executed_at?: string | null;
  created_at: string;
}

export interface MCPToolDef {
  tool_id: string;
  description: string;
  allowed_roles: string[];
  requires_approval: boolean;
  timeout_seconds: number;
}

export interface ToolExecutionItem {
  id: string;
  employee_id: string;
  tool_name: string;
  status: string;
  duration_ms: number;
  error_message?: string | null;
  created_at: string;
}

export interface AuditLogItem {
  id: string;
  actor_id?: string | null;
  actor_email?: string | null;
  action: string;
  resource_type: string;
  resource_id?: string | null;
  outcome: string;
  details_json: Record<string, unknown>;
  trace_id?: string | null;
  created_at: string;
}

export interface MonitoringSummary {
  total_requests: number;
  completed_requests: number;
  pending_approvals: number;
  blocked_requests: number;
  failed_requests: number;
  avg_latency_ms: number;
  total_tokens: number;
  tool_executions_count: number;
  tool_failures_count: number;
  langfuse_enabled: boolean;
}
