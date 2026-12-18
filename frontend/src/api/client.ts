import type {
  AIRequestItem,
  AgentQueryResponse,
  ApprovalItem,
  AuditLogItem,
  DocumentItem,
  Employee,
  MCPToolDef,
  MonitoringSummary,
  SupportTicket,
  ToolExecutionItem,
} from '../types';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1';

class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = localStorage.getItem('eaio_token');
  const headers = new Headers(options.headers || {});
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }
  if (!(options.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      msg = data.detail || msg;
    } catch {
      // ignore json parse failure
    }
    throw new ApiError(msg, res.status);
  }
  if (res.status === 204) {
    return undefined as T;
  }
  return res.json() as Promise<T>;
}

export const api = {
  login: (email: string, password: string) =>
    request<{ access_token: string; employee: Employee }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),
  me: () => request<Employee>('/auth/me'),
  listEmployees: () => request<Employee[]>('/auth/employees'),
  createEmployee: (payload: {
    employee_code: string;
    email: string;
    full_name: string;
    department: string;
    title: string;
    role: string;
    password: string;
  }) =>
    request<Employee>('/auth/employees', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  queryAgent: (query: string, department_hint?: string) =>
    request<AgentQueryResponse>('/agent/query', {
      method: 'POST',
      body: JSON.stringify({ query, department_hint: department_hint || null }),
    }),
  getHistory: () => request<AIRequestItem[]>('/agent/history'),

  listDocuments: (category?: string) =>
    request<DocumentItem[]>(category ? `/knowledge/documents?category=${encodeURIComponent(category)}` : '/knowledge/documents'),
  uploadDocument: (form: FormData) =>
    request<DocumentItem>('/knowledge/documents', {
      method: 'POST',
      body: form,
    }),
  deleteDocument: (id: string) =>
    request<void>(`/knowledge/documents/${id}`, { method: 'DELETE' }),

  listTickets: () => request<SupportTicket[]>('/tickets'),
  createTicket: (payload: {
    subject: string;
    description: string;
    category: string;
    priority: string;
    assigned_department: string;
  }) =>
    request<SupportTicket>('/tickets', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  updateTicketStatus: (id: string, status: string) =>
    request<SupportTicket>(`/tickets/${id}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    }),

  listApprovals: () => request<ApprovalItem[]>('/approvals'),
  approveRequest: (id: string, note: string) =>
    request<ApprovalItem>(`/approvals/${id}/approve`, {
      method: 'POST',
      body: JSON.stringify({ note }),
    }),
  rejectRequest: (id: string, note: string) =>
    request<ApprovalItem>(`/approvals/${id}/reject`, {
      method: 'POST',
      body: JSON.stringify({ note }),
    }),

  listTools: () => request<{ tools: MCPToolDef[] }>('/operations/tools'),
  listToolExecutions: () => request<ToolExecutionItem[]>('/operations/tool-executions'),
  listAuditLogs: () => request<AuditLogItem[]>('/operations/audit-logs'),
  getMonitoring: () => request<MonitoringSummary>('/operations/monitoring'),
};
