import { create } from "zustand";

export const useQaStore = create((set) => ({
  profile: null, // { id, color, name, teamId, teamLabel }

  requirement: "",

  scenarios: [],
  testcases: [],
  summary: "",

  status: "idle", // idle | loading | done | error
  error: null,

  // 세션 히스토리
  sessions: [
    { id: "s1", name: "로그인 실패 횟수 기반 잠금",  docCount: 2, tcCount: 8,  status: "active" },
    { id: "s2", name: "결제 전 재고 소진 처리",      docCount: 3, tcCount: 12, status: "done"   },
  ],
  activeSessionId: "s1",

  setProfile: (p) => set({ profile: p }),
  setRequirement: (r) => set({ requirement: r }),
  setScenarios: (s) => set({ scenarios: s }),
  setTestcases: (t) => set({ testcases: t }),
  setSummary: (s) => set({ summary: s }),
  setStatus: (s) => set({ status: s }),
  setError: (e) => set({ error: e }),

  addSession: () =>
    set((state) => {
      // 이미 "새 작업" 세션이 존재하면 그것을 활성화
      const existing = state.sessions.find((s) => s.name === "새 작업" && s.docCount === 0 && s.tcCount === 0);
      if (existing) {
        return { activeSessionId: existing.id };
      }
      const id = `s-${Date.now()}`;
      return {
        sessions: [
          { id, name: "새 작업", docCount: 0, tcCount: 0, status: "active" },
          ...state.sessions,
        ],
        activeSessionId: id,
      };
    }),

  setActiveSession: (id) => set({ activeSessionId: id }),

  updateActiveSession: (data) =>
    set((state) => ({
      sessions: state.sessions.map((s) =>
        s.id === state.activeSessionId ? { ...s, ...data } : s
      ),
    })),

  setAll: ({ scenarios, testcases, summary }) =>
    set({
      scenarios: scenarios || [],
      testcases: testcases || [],
      summary: summary || "",
    }),

  reset: () =>
    set({
      scenarios: [],
      testcases: [],
      summary: "",
      status: "idle",
      error: null,
    }),
}));