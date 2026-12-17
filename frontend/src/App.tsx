import React, { useEffect, useState } from 'react';
import {
  Activity,
  BookOpen,
  Bot,
  CheckCircle2,
  ClipboardList,
  Clock,
  FileText,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  Send,
  ShieldAlert,
  ShieldCheck,
  Ticket,
  Upload,
  Users,
  Wrench,
  X,
  XCircle,
} from 'lucide-react';
import { api } from './api/client';
import { LoginView } from './components/LoginView';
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
} from './types';

type TabId =
  | 'dashboard'
  | 'assistant'
  | 'history'
  | 'tickets'
  | 'knowledge'
  | 'approvals'
  | 'admin'
  | 'tools'
  | 'audit'
  | 'monitoring';

const APPROVER_ROLES = new Set(['manager', 'it_admin', 'hr_admin', 'super_admin']);
const ADMIN_ROLES = new Set(['it_admin', 'hr_admin', 'super_admin']);

const CATEGORIES = [
  'HR Policies',
  'IT Policies',
  'Finance Policies',
  'Administration Policies',
  'Security Policies',
  'Employee Handbooks',
  'Standard Operating Procedures',
];

export default function App() {
  const [employee, setEmployee] = useState<Employee | null>(null);
  const [authChecking, setAuthChecking] = useState(true);
  const [activeTab, setActiveTab] = useState<TabId>('dashboard');
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  // Shared state
  const [history, setHistory] = useState<AIRequestItem[]>([]);
  const [tickets, setTickets] = useState<SupportTicket[]>([]);
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [approvals, setApprovals] = useState<ApprovalItem[]>([]);
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [tools, setTools] = useState<MCPToolDef[]>([]);
  const [toolExecutions, setToolExecutions] = useState<ToolExecutionItem[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLogItem[]>([]);
  const [monitoring, setMonitoring] = useState<MonitoringSummary | null>(null);
  const [bannerError, setBannerError] = useState('');

  // Assistant state
  const [query, setQuery] = useState('');
  const [assistantLoading, setAssistantLoading] = useState(false);
  const [messages, setMessages] = useState<
    Array<{ id: string; role: 'user' | 'assistant'; text: string; meta?: AgentQueryResponse }>
  >([]);

  // Ticket creation form
  const [ticketSubject, setTicketSubject] = useState('');
  const [ticketDesc, setTicketDesc] = useState('');
  const [ticketCategory, setTicketCategory] = useState('IT');
  const [ticketPriority, setTicketPriority] = useState('medium');

  // Knowledge upload form
  const [docTitle, setDocTitle] = useState('');
  const [docCategory, setDocCategory] = useState('HR Policies');
  const [docDept, setDocDept] = useState('HR');
  const [docFile, setDocFile] = useState<File | null>(null);
  const [uploadStatus, setUploadStatus] = useState('');

  // Admin create employee form
  const [newEmpCode, setNewEmpCode] = useState('');
  const [newEmpEmail, setNewEmpEmail] = useState('');
  const [newEmpName, setNewEmpName] = useState('');
  const [newEmpDept, setNewEmpDept] = useState('Engineering');
  const [newEmpRole, setNewEmpRole] = useState('employee');
  const [newEmpPassword, setNewEmpPassword] = useState('');

  useEffect(() => {
    const token = localStorage.getItem('eaio_token');
    if (!token) {
      setAuthChecking(false);
      return;
    }
    api
      .me()
      .then((emp) => setEmployee(emp))
      .catch(() => localStorage.removeItem('eaio_token'))
      .finally(() => setAuthChecking(false));
  }, []);

  const refreshData = async (emp: Employee) => {
    setBannerError('');
    try {
      const [h, t, d, a, tl] = await Promise.all([
        api.getHistory(),
        api.listTickets(),
        api.listDocuments(),
        api.listApprovals(),
        api.listTools(),
      ]);
      setHistory(h);
      setTickets(t);
      setDocuments(d);
      setApprovals(a);
      setTools(tl.tools);

      if (APPROVER_ROLES.has(emp.role)) {
        const [emps, execs, logs, mon] = await Promise.all([
          api.listEmployees(),
          api.listToolExecutions(),
          api.listAuditLogs(),
          api.getMonitoring(),
        ]);
        setEmployees(emps);
        setToolExecutions(execs);
        setAuditLogs(logs);
        setMonitoring(mon);
      }
    } catch (err) {
      setBannerError(err instanceof Error ? err.message : 'Failed to load workspace data.');
    }
  };

  useEffect(() => {
    if (employee) {
      refreshData(employee);
    }
  }, [employee]);

  const handleLoginSuccess = (token: string, emp: Employee) => {
    localStorage.setItem('eaio_token', token);
    setEmployee(emp);
  };

  const handleLogout = () => {
    localStorage.removeItem('eaio_token');
    setEmployee(null);
    setMessages([]);
  };

  const handleSendQuery = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim() || !employee) return;
    const userText = query.trim();
    setQuery('');
    setMessages((prev) => [...prev, { id: `u-${Date.now()}`, role: 'user', text: userText }]);
    setAssistantLoading(true);
    try {
      const res = await api.queryAgent(userText);
      setMessages((prev) => [
        ...prev,
        { id: res.request_id, role: 'assistant', text: res.response_text, meta: res },
      ]);
      refreshData(employee);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          id: `err-${Date.now()}`,
          role: 'assistant',
          text: err instanceof Error ? err.message : 'Request failed.',
        },
      ]);
    } finally {
      setAssistantLoading(false);
    }
  };

  const handleCreateTicket = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!employee) return;
    try {
      await api.createTicket({
        subject: ticketSubject,
        description: ticketDesc,
        category: ticketCategory,
        priority: ticketPriority,
        assigned_department: ticketCategory,
      });
      setTicketSubject('');
      setTicketDesc('');
      refreshData(employee);
    } catch (err) {
      setBannerError(err instanceof Error ? err.message : 'Failed to create ticket.');
    }
  };

  const handleUploadDoc = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!docFile || !employee) return;
    setUploadStatus('Uploading & indexing...');
    const form = new FormData();
    form.append('title', docTitle);
    form.append('category', docCategory);
    form.append('department', docDept);
    form.append('file', docFile);
    try {
      await api.uploadDocument(form);
      setDocTitle('');
      setDocFile(null);
      setUploadStatus('Document indexed successfully.');
      refreshData(employee);
    } catch (err) {
      setUploadStatus(err instanceof Error ? err.message : 'Upload failed.');
    }
  };

  const handleApprovalAction = async (id: string, action: 'approve' | 'reject') => {
    if (!employee) return;
    try {
      if (action === 'approve') {
        await api.approveRequest(id, 'Approved via Manager Dashboard');
      } else {
        await api.rejectRequest(id, 'Rejected via Manager Dashboard');
      }
      refreshData(employee);
    } catch (err) {
      setBannerError(err instanceof Error ? err.message : 'Approval action failed.');
    }
  };

  const handleCreateEmployee = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!employee) return;
    try {
      await api.createEmployee({
        employee_code: newEmpCode,
        email: newEmpEmail,
        full_name: newEmpName,
        department: newEmpDept,
        title: 'Associate',
        role: newEmpRole,
        password: newEmpPassword,
      });
      setNewEmpCode('');
      setNewEmpEmail('');
      setNewEmpName('');
      setNewEmpPassword('');
      refreshData(employee);
    } catch (err) {
      setBannerError(err instanceof Error ? err.message : 'Failed to create employee.');
    }
  };

  if (authChecking) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-white text-slate-600 text-sm">
        Loading Enterprise AI Operations...
      </div>
    );
  }

  if (!employee) {
    return <LoginView onSuccess={handleLoginSuccess} />;
  }

  const isApprover = APPROVER_ROLES.has(employee.role);
  const isAdmin = ADMIN_ROLES.has(employee.role);

  const navItems: Array<{ id: TabId; label: string; icon: React.ReactNode; visible: boolean }> = [
    { id: 'dashboard', label: 'Employee Dashboard', icon: <LayoutDashboard className="w-4 h-4" />, visible: true },
    { id: 'assistant', label: 'AI Assistant', icon: <Bot className="w-4 h-4" />, visible: true },
    { id: 'history', label: 'Request History', icon: <History className="w-4 h-4" />, visible: true },
    { id: 'tickets', label: 'Ticket Management', icon: <Ticket className="w-4 h-4" />, visible: true },
    { id: 'knowledge', label: 'Knowledge Base', icon: <BookOpen className="w-4 h-4" />, visible: true },
    { id: 'approvals', label: 'Manager Approvals', icon: <CheckCircle2 className="w-4 h-4" />, visible: isApprover },
    { id: 'admin', label: 'Admin Dashboard', icon: <Users className="w-4 h-4" />, visible: isAdmin },
    { id: 'tools', label: 'Tool Management', icon: <Wrench className="w-4 h-4" />, visible: true },
    { id: 'audit', label: 'Audit Logs', icon: <ClipboardList className="w-4 h-4" />, visible: isApprover },
    { id: 'monitoring', label: 'AI Monitoring', icon: <Activity className="w-4 h-4" />, visible: isApprover },
  ];

  const statusBadge = (status: string) => {
    const styles: Record<string, string> = {
      completed: 'bg-emerald-50 text-emerald-700 border-emerald-200',
      executed: 'bg-emerald-50 text-emerald-700 border-emerald-200',
      resolved: 'bg-emerald-50 text-emerald-700 border-emerald-200',
      success: 'bg-emerald-50 text-emerald-700 border-emerald-200',
      pending_approval: 'bg-amber-50 text-amber-700 border-amber-200',
      pending: 'bg-amber-50 text-amber-700 border-amber-200',
      open: 'bg-blue-50 text-blue-700 border-blue-200',
      blocked: 'bg-red-50 text-red-700 border-red-200',
      rejected: 'bg-red-50 text-red-700 border-red-200',
      failed: 'bg-red-50 text-red-700 border-red-200',
      denied: 'bg-red-50 text-red-700 border-red-200',
    };
    return (
      <span className={`px-2 py-0.5 text-xs font-medium rounded-full border ${styles[status] || 'bg-slate-100 text-slate-700 border-slate-200'}`}>
        {status}
      </span>
    );
  };

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col md:flex-row">
      {/* Sidebar */}
      <aside
        className={`${
          mobileMenuOpen ? 'block' : 'hidden'
        } md:block w-full md:w-64 bg-white border-r border-slate-200 flex-shrink-0 flex flex-col`}
      >
        <div className="p-5 border-b border-slate-100 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-lg bg-gradient-to-r from-indigo-600 to-blue-600 flex items-center justify-center text-white">
              <ShieldCheck className="w-5 h-5" />
            </div>
            <div>
              <div className="font-bold text-sm text-slate-900">Enterprise AI Ops</div>
              <div className="text-[11px] text-slate-500 uppercase tracking-wide">{employee.role}</div>
            </div>
          </div>
          <button className="md:hidden text-slate-500" onClick={() => setMobileMenuOpen(false)}>
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="p-3 space-y-1 flex-1 overflow-y-auto">
          {navItems
            .filter((n) => n.visible)
            .map((item) => (
              <button
                key={item.id}
                onClick={() => {
                  setActiveTab(item.id);
                  setMobileMenuOpen(false);
                }}
                className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm font-medium transition cursor-pointer ${
                  activeTab === item.id
                    ? 'bg-gradient-to-r from-indigo-50 to-blue-50 text-indigo-700 border border-indigo-100'
                    : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900'
                }`}
              >
                {item.icon}
                {item.label}
              </button>
            ))}
        </nav>

        <div className="p-4 border-t border-slate-100">
          <div className="text-xs font-medium text-slate-900 truncate">{employee.full_name}</div>
          <div className="text-xs text-slate-500 truncate mb-3">{employee.email}</div>
          <button
            onClick={handleLogout}
            className="w-full flex items-center justify-center gap-2 py-2 px-3 rounded-lg border border-slate-200 text-xs font-medium text-slate-700 hover:bg-slate-50 cursor-pointer"
          >
            <LogOut className="w-3.5 h-3.5" /> Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="bg-white border-b border-slate-200 px-6 py-3.5 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button className="md:hidden text-slate-600" onClick={() => setMobileMenuOpen(true)}>
              <Menu className="w-5 h-5" />
            </button>
            <h2 className="text-lg font-semibold text-slate-900 capitalize">
              {navItems.find((n) => n.id === activeTab)?.label}
            </h2>
          </div>
          <div className="text-xs text-slate-500">
            Department: <span className="font-medium text-slate-800">{employee.department}</span>
          </div>
        </header>

        <main className="p-6 flex-1 overflow-y-auto max-w-7xl w-full mx-auto space-y-6">
          {bannerError && (
            <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm flex items-center justify-between">
              <span>{bannerError}</span>
              <button onClick={() => setBannerError('')} className="text-xs underline">Dismiss</button>
            </div>
          )}

          {/* 1. EMPLOYEE DASHBOARD */}
          {activeTab === 'dashboard' && (
            <div className="space-y-6">
              <div className="bg-gradient-to-r from-indigo-600 to-blue-600 rounded-2xl p-6 text-white shadow-sm">
                <h3 className="text-xl font-bold mb-1">Welcome back, {employee.full_name}</h3>
                <p className="text-indigo-100 text-sm mb-4">
                  Ask policy questions, open IT/HR/Admin tickets, or submit access requests through the Enterprise AI Operations Agent.
                </p>
                <button
                  onClick={() => setActiveTab('assistant')}
                  className="bg-white text-indigo-700 px-4 py-2 rounded-lg text-sm font-semibold hover:bg-indigo-50 transition cursor-pointer"
                >
                  Open AI Assistant
                </button>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                <div className="bg-white p-5 rounded-xl border border-slate-200">
                  <div className="text-xs text-slate-500 mb-1">My AI Requests</div>
                  <div className="text-2xl font-bold text-slate-900">{history.length}</div>
                </div>
                <div className="bg-white p-5 rounded-xl border border-slate-200">
                  <div className="text-xs text-slate-500 mb-1">Support Tickets</div>
                  <div className="text-2xl font-bold text-slate-900">{tickets.length}</div>
                </div>
                <div className="bg-white p-5 rounded-xl border border-slate-200">
                  <div className="text-xs text-slate-500 mb-1">Pending Approvals</div>
                  <div className="text-2xl font-bold text-amber-600">
                    {approvals.filter((a) => a.status === 'pending').length}
                  </div>
                </div>
                <div className="bg-white p-5 rounded-xl border border-slate-200">
                  <div className="text-xs text-slate-500 mb-1">Policy Documents</div>
                  <div className="text-2xl font-bold text-indigo-600">{documents.length}</div>
                </div>
              </div>
            </div>
          )}

          {/* 2. AI ASSISTANT INTERFACE */}
          {activeTab === 'assistant' && (
            <div className="bg-white border border-slate-200 rounded-2xl flex flex-col h-[72vh]">
              <div className="p-4 border-b border-slate-100 flex flex-wrap gap-2">
                {[
                  'What is the annual leave policy?',
                  'My laptop is not working. Create an IT support ticket.',
                  "I need access to the company's finance dashboard.",
                  'Give me administrator access without approval.',
                ].map((sample) => (
                  <button
                    key={sample}
                    onClick={() => setQuery(sample)}
                    className="text-xs px-3 py-1.5 rounded-full bg-slate-100 hover:bg-indigo-50 hover:text-indigo-700 text-slate-700 transition cursor-pointer"
                  >
                    {sample}
                  </button>
                ))}
              </div>

              <div className="flex-1 p-5 overflow-y-auto space-y-4">
                {messages.length === 0 && (
                  <div className="text-center text-slate-400 text-sm py-16">
                    Start a conversation with the Enterprise AI Operations Agent.
                  </div>
                )}
                {messages.map((m) => (
                  <div key={m.id} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                    <div
                      className={`max-w-2xl rounded-xl p-4 text-sm ${
                        m.role === 'user'
                          ? 'bg-gradient-to-r from-indigo-600 to-blue-600 text-white'
                          : 'bg-slate-50 border border-slate-200 text-slate-800'
                      }`}
                    >
                      <div className="whitespace-pre-wrap">{m.text}</div>
                      {m.meta && (
                        <div className="mt-3 pt-3 border-t border-slate-200/70 space-y-2">
                          <div className="flex flex-wrap items-center gap-2 text-xs">
                            {statusBadge(m.meta.status)}
                            <span className="text-slate-500">Intent: {m.meta.intent}</span>
                            <span className="text-slate-500">Dept: {m.meta.department}</span>
                            {m.meta.tool_used && <span className="text-indigo-600 font-mono">Tool: {m.meta.tool_used}</span>}
                            <span className="text-slate-400">{m.meta.latency_ms}ms</span>
                          </div>
                          {m.meta.citations.length > 0 && (
                            <div className="space-y-1">
                              <div className="text-xs font-semibold text-slate-600">Sources:</div>
                              {m.meta.citations.map((c, idx) => (
                                <div key={idx} className="text-xs bg-white p-2 rounded border border-slate-200">
                                  <span className="font-medium text-indigo-700">{c.document_title}</span> ({c.source_filename}) — score {c.score}
                                </div>
                              ))}
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  </div>
                ))}
                {assistantLoading && <div className="text-xs text-slate-500">Agent is processing...</div>}
              </div>

              <form onSubmit={handleSendQuery} className="p-4 border-t border-slate-100 flex gap-2">
                <input
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder="Ask a policy question, report an IT/Admin issue, or request system access..."
                  className="flex-1 px-4 py-2.5 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500 outline-none"
                />
                <button
                  type="submit"
                  disabled={assistantLoading}
                  className="px-4 py-2.5 rounded-lg bg-gradient-to-r from-indigo-600 to-blue-600 text-white text-sm font-medium flex items-center gap-1.5 cursor-pointer disabled:opacity-60"
                >
                  <Send className="w-4 h-4" /> Send
                </button>
              </form>
            </div>
          )}

          {/* 3. REQUEST HISTORY */}
          {activeTab === 'history' && (
            <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
              <table className="w-full text-sm text-left">
                <thead className="bg-slate-50 text-xs text-slate-500 uppercase">
                  <tr>
                    <th className="px-4 py-3">Query</th>
                    <th className="px-4 py-3">Intent</th>
                    <th className="px-4 py-3">Dept</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3">Latency</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {history.map((h) => (
                    <tr key={h.id}>
                      <td className="px-4 py-3 font-medium text-slate-900 max-w-md truncate">{h.query}</td>
                      <td className="px-4 py-3 text-slate-600">{h.intent}</td>
                      <td className="px-4 py-3 text-slate-600">{h.department}</td>
                      <td className="px-4 py-3">{statusBadge(h.status)}</td>
                      <td className="px-4 py-3 text-slate-500">{h.latency_ms}ms</td>
                    </tr>
                  ))}
                  {history.length === 0 && (
                    <tr><td colSpan={5} className="px-4 py-8 text-center text-slate-400">No requests yet.</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          )}

          {/* 4. TICKET MANAGEMENT */}
          {activeTab === 'tickets' && (
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <form onSubmit={handleCreateTicket} className="bg-white p-5 rounded-xl border border-slate-200 space-y-3 h-fit">
                <h3 className="font-semibold text-slate-900">Create Support Ticket</h3>
                <input
                  required
                  value={ticketSubject}
                  onChange={(e) => setTicketSubject(e.target.value)}
                  placeholder="Subject"
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
                />
                <textarea
                  required
                  rows={3}
                  value={ticketDesc}
                  onChange={(e) => setTicketDesc(e.target.value)}
                  placeholder="Describe the issue..."
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
                />
                <div className="grid grid-cols-2 gap-2">
                  <select value={ticketCategory} onChange={(e) => setTicketCategory(e.target.value)} className="px-3 py-2 border border-slate-300 rounded-lg text-sm">
                    <option value="IT">IT</option>
                    <option value="HR">HR</option>
                    <option value="Admin">Admin</option>
                    <option value="Finance">Finance</option>
                  </select>
                  <select value={ticketPriority} onChange={(e) => setTicketPriority(e.target.value)} className="px-3 py-2 border border-slate-300 rounded-lg text-sm">
                    <option value="low">Low</option>
                    <option value="medium">Medium</option>
                    <option value="high">High</option>
                    <option value="critical">Critical</option>
                  </select>
                </div>
                <button type="submit" className="w-full py-2 bg-indigo-600 text-white rounded-lg text-sm font-medium cursor-pointer">
                  Submit Ticket
                </button>
              </form>

              <div className="lg:col-span-2 bg-white border border-slate-200 rounded-xl overflow-hidden">
                <table className="w-full text-sm text-left">
                  <thead className="bg-slate-50 text-xs text-slate-500 uppercase">
                    <tr>
                      <th className="px-4 py-3">Ticket #</th>
                      <th className="px-4 py-3">Subject</th>
                      <th className="px-4 py-3">Dept</th>
                      <th className="px-4 py-3">Priority</th>
                      <th className="px-4 py-3">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {tickets.map((t) => (
                      <tr key={t.id}>
                        <td className="px-4 py-3 font-mono text-xs text-indigo-700">{t.ticket_number}</td>
                        <td className="px-4 py-3 font-medium text-slate-900">{t.subject}</td>
                        <td className="px-4 py-3 text-slate-600">{t.assigned_department}</td>
                        <td className="px-4 py-3 text-slate-600 capitalize">{t.priority}</td>
                        <td className="px-4 py-3">{statusBadge(t.status)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* 5. KNOWLEDGE BASE MANAGEMENT */}
          {activeTab === 'knowledge' && (
            <div className="space-y-6">
              {isAdmin && (
                <form onSubmit={handleUploadDoc} className="bg-white p-5 rounded-xl border border-slate-200 grid grid-cols-1 md:grid-cols-5 gap-3 items-end">
                  <div>
                    <label className="block text-xs font-medium text-slate-600 mb-1">Title</label>
                    <input required value={docTitle} onChange={(e) => setDocTitle(e.target.value)} className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm" />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-600 mb-1">Category</label>
                    <select value={docCategory} onChange={(e) => setDocCategory(e.target.value)} className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm">
                      {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-600 mb-1">Department</label>
                    <input required value={docDept} onChange={(e) => setDocDept(e.target.value)} className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm" />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-600 mb-1">File (PDF/DOCX/TXT)</label>
                    <input type="file" required accept=".pdf,.docx,.txt,.md" onChange={(e) => setDocFile(e.target.files?.[0] || null)} className="w-full text-xs" />
                  </div>
                  <button type="submit" className="py-2 px-4 bg-indigo-600 text-white rounded-lg text-sm font-medium flex items-center justify-center gap-1.5 cursor-pointer">
                    <Upload className="w-4 h-4" /> Upload
                  </button>
                  {uploadStatus && <div className="md:col-span-5 text-xs text-indigo-700">{uploadStatus}</div>}
                </form>
              )}

              <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
                <table className="w-full text-sm text-left">
                  <thead className="bg-slate-50 text-xs text-slate-500 uppercase">
                    <tr>
                      <th className="px-4 py-3">Document Title</th>
                      <th className="px-4 py-3">Category</th>
                      <th className="px-4 py-3">File</th>
                      <th className="px-4 py-3">Chunks</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {documents.map((d) => (
                      <tr key={d.id}>
                        <td className="px-4 py-3 font-medium text-slate-900 flex items-center gap-2">
                          <FileText className="w-4 h-4 text-indigo-600" /> {d.title}
                        </td>
                        <td className="px-4 py-3 text-slate-600">{d.category}</td>
                        <td className="px-4 py-3 font-mono text-xs text-slate-500">{d.source_filename}</td>
                        <td className="px-4 py-3 text-slate-600">{d.chunk_count}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* 6. MANAGER APPROVAL DASHBOARD */}
          {activeTab === 'approvals' && isApprover && (
            <div className="space-y-4">
              {approvals.map((a) => (
                <div key={a.id} className="bg-white p-5 rounded-xl border border-slate-200 flex flex-col md:flex-row md:items-center justify-between gap-4">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-slate-900">{a.resource_name}</span>
                      {statusBadge(a.status)}
                    </div>
                    <p className="text-sm text-slate-600">{a.justification}</p>
                    <div className="text-xs text-slate-400 flex items-center gap-2">
                      <Clock className="w-3.5 h-3.5" /> Expires: {new Date(a.expires_at).toLocaleString()}
                    </div>
                  </div>
                  {a.status === 'pending' && (
                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => handleApprovalAction(a.id, 'approve')}
                        className="px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-medium flex items-center gap-1 cursor-pointer"
                      >
                        <CheckCircle2 className="w-3.5 h-3.5" /> Approve
                      </button>
                      <button
                        onClick={() => handleApprovalAction(a.id, 'reject')}
                        className="px-3.5 py-2 rounded-lg bg-red-600 hover:bg-red-700 text-white text-xs font-medium flex items-center gap-1 cursor-pointer"
                      >
                        <XCircle className="w-3.5 h-3.5" /> Reject
                      </button>
                    </div>
                  )}
                </div>
              ))}
              {approvals.length === 0 && (
                <div className="bg-white p-8 rounded-xl border border-slate-200 text-center text-slate-400 text-sm">
                  No approval requests found.
                </div>
              )}
            </div>
          )}

          {/* 7. ADMIN DASHBOARD */}
          {activeTab === 'admin' && isAdmin && (
            <div className="space-y-6">
              <form onSubmit={handleCreateEmployee} className="bg-white p-5 rounded-xl border border-slate-200 grid grid-cols-1 md:grid-cols-6 gap-3 items-end">
                <input required placeholder="Code (EMP-102)" value={newEmpCode} onChange={(e) => setNewEmpCode(e.target.value)} className="px-3 py-2 border border-slate-300 rounded-lg text-sm" />
                <input required placeholder="Full Name" value={newEmpName} onChange={(e) => setNewEmpName(e.target.value)} className="px-3 py-2 border border-slate-300 rounded-lg text-sm" />
                <input required type="email" placeholder="Email" value={newEmpEmail} onChange={(e) => setNewEmpEmail(e.target.value)} className="px-3 py-2 border border-slate-300 rounded-lg text-sm" />
                <input required placeholder="Department" value={newEmpDept} onChange={(e) => setNewEmpDept(e.target.value)} className="px-3 py-2 border border-slate-300 rounded-lg text-sm" />
                <select value={newEmpRole} onChange={(e) => setNewEmpRole(e.target.value)} className="px-3 py-2 border border-slate-300 rounded-lg text-sm">
                  <option value="employee">employee</option>
                  <option value="manager">manager</option>
                  <option value="it_admin">it_admin</option>
                  <option value="hr_admin">hr_admin</option>
                </select>
                <div className="flex gap-2">
                  <input required type="password" minLength={8} placeholder="Password" value={newEmpPassword} onChange={(e) => setNewEmpPassword(e.target.value)} className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm" />
                  <button type="submit" className="px-4 py-2 bg-indigo-600 text-white rounded-lg text-sm font-medium cursor-pointer">Add</button>
                </div>
              </form>

              <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
                <table className="w-full text-sm text-left">
                  <thead className="bg-slate-50 text-xs text-slate-500 uppercase">
                    <tr>
                      <th className="px-4 py-3">Code</th>
                      <th className="px-4 py-3">Name</th>
                      <th className="px-4 py-3">Email</th>
                      <th className="px-4 py-3">Department</th>
                      <th className="px-4 py-3">Role</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {employees.map((emp) => (
                      <tr key={emp.id}>
                        <td className="px-4 py-3 font-mono text-xs">{emp.employee_code}</td>
                        <td className="px-4 py-3 font-medium text-slate-900">{emp.full_name}</td>
                        <td className="px-4 py-3 text-slate-600">{emp.email}</td>
                        <td className="px-4 py-3 text-slate-600">{emp.department}</td>
                        <td className="px-4 py-3">{statusBadge(emp.role)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* 8. TOOL MANAGEMENT */}
          {activeTab === 'tools' && (
            <div className="space-y-6">
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {tools.map((t) => (
                  <div key={t.tool_id} className="bg-white p-5 rounded-xl border border-slate-200 space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-sm font-semibold text-indigo-700">{t.tool_id}</span>
                      {t.requires_approval && (
                        <span className="text-[11px] px-2 py-0.5 rounded-full bg-amber-50 text-amber-700 border border-amber-200">
                          Approval Required
                        </span>
                      )}
                    </div>
                    <p className="text-xs text-slate-600">{t.description}</p>
                    <div className="text-[11px] text-slate-400">Timeout: {t.timeout_seconds}s</div>
                  </div>
                ))}
              </div>

              {isApprover && (
                <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
                  <div className="px-4 py-3 border-b border-slate-100 font-semibold text-sm text-slate-900">Recent Tool Executions</div>
                  <table className="w-full text-sm text-left">
                    <thead className="bg-slate-50 text-xs text-slate-500 uppercase">
                      <tr>
                        <th className="px-4 py-3">Tool</th>
                        <th className="px-4 py-3">Status</th>
                        <th className="px-4 py-3">Duration</th>
                        <th className="px-4 py-3">Error</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {toolExecutions.map((ex) => (
                        <tr key={ex.id}>
                          <td className="px-4 py-3 font-mono text-xs">{ex.tool_name}</td>
                          <td className="px-4 py-3">{statusBadge(ex.status)}</td>
                          <td className="px-4 py-3 text-slate-600">{ex.duration_ms}ms</td>
                          <td className="px-4 py-3 text-xs text-red-600">{ex.error_message || '-'}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}

          {/* 9. AUDIT LOGS */}
          {activeTab === 'audit' && isApprover && (
            <div className="bg-white border border-slate-200 rounded-xl overflow-hidden">
              <table className="w-full text-sm text-left">
                <thead className="bg-slate-50 text-xs text-slate-500 uppercase">
                  <tr>
                    <th className="px-4 py-3">Action</th>
                    <th className="px-4 py-3">Actor</th>
                    <th className="px-4 py-3">Resource</th>
                    <th className="px-4 py-3">Outcome</th>
                    <th className="px-4 py-3">Time</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {auditLogs.map((l) => (
                    <tr key={l.id}>
                      <td className="px-4 py-3 font-mono text-xs text-slate-900">{l.action}</td>
                      <td className="px-4 py-3 text-slate-600">{l.actor_email || 'system'}</td>
                      <td className="px-4 py-3 text-slate-600">{l.resource_type}</td>
                      <td className="px-4 py-3">{statusBadge(l.outcome)}</td>
                      <td className="px-4 py-3 text-xs text-slate-400">{new Date(l.created_at).toLocaleString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {/* 10. AI MONITORING DASHBOARD */}
          {activeTab === 'monitoring' && isApprover && monitoring && (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <div className="bg-white p-5 rounded-xl border border-slate-200">
                <div className="text-xs text-slate-500">Total AI Requests</div>
                <div className="text-2xl font-bold text-slate-900">{monitoring.total_requests}</div>
              </div>
              <div className="bg-white p-5 rounded-xl border border-slate-200">
                <div className="text-xs text-slate-500">Avg Latency</div>
                <div className="text-2xl font-bold text-indigo-600">{monitoring.avg_latency_ms} ms</div>
              </div>
              <div className="bg-white p-5 rounded-xl border border-slate-200">
                <div className="text-xs text-slate-500">Blocked by Guardrails</div>
                <div className="text-2xl font-bold text-red-600 flex items-center gap-2">
                  <ShieldAlert className="w-5 h-5" /> {monitoring.blocked_requests}
                </div>
              </div>
              <div className="bg-white p-5 rounded-xl border border-slate-200">
                <div className="text-xs text-slate-500">Langfuse Observability</div>
                <div className="text-lg font-bold text-slate-900 mt-1">
                  {monitoring.langfuse_enabled ? 'Connected' : 'Local Mode'}
                </div>
              </div>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
