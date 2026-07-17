export type User = {
  id: string;
  username: string;
  role: "system_admin" | "access_admin";
};
export type Employee = {
  id: string;
  employee_no: string;
  name: string;
  department: string;
  active: boolean;
  valid_until: string | null;
};
export type Event = {
  id: string;
  employee_label: string;
  source: string;
  result: string;
  reason: string;
  created_at: string;
};
async function call<T>(url: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`/api${url}`, {
    credentials: "include",
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (!response.ok)
    throw new Error(
      (await response.json().catch(() => ({ detail: "请求失败" }))).detail ||
        "请求失败",
    );
  return response.status === 204 ? (undefined as T) : response.json();
}
export const api = {
  login: (username: string, password: string) =>
    call<User>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    }),
  me: () => call<User>("/auth/me"),
  logout: () => call<void>("/auth/logout", { method: "POST" }),
  people: () => call<Employee[]>("/people"),
  createPerson: (body: Omit<Employee, "id">) =>
    call<Employee>("/people", { method: "POST", body: JSON.stringify(body) }),
  events: () => call<Event[]>("/events"),
  health: () => call<any>("/health/ready"),
  settings: () => call<any>("/settings"),
  remoteUnlock: (reason: string) =>
    call<any>("/access/remote-unlock", {
      method: "POST",
      body: JSON.stringify({ door_id: "main-door", reason }),
    }),
  updateSecurity: (body: any) =>
    call<any>("/settings/security", {
      method: "PATCH",
      body: JSON.stringify(body),
    }),
};
