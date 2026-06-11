import { create } from "zustand";

const API_BASE = "";

async function apiPost(path, body) {
  const resp = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!resp.ok) {
    const text = await resp.text().catch(() => "");
    throw new Error(`HTTP ${resp.status}: ${text}`);
  }
  return resp.json();
}

function generateThreadId() {
  return `thread_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;
}

function deriveTitle(messages) {
  const first = messages.find((m) => m.role === "user");
  if (!first) return "新会话";
  const text = typeof first.content === "string" ? first.content : "";
  return text.length > 20 ? text.slice(0, 20) + "…" : text || "新会话";
}

const useAgent = create((set, get) => ({
  threadId: generateThreadId(),
  messages: [],
  userProfile: null,
  itinerary: null,
  routePlan: null,
  foodPlan: null,
  planningLog: [],
  alternativePlansCount: 0,
  travelTitle: "",
  phase: "idle",
  isLoading: false,
  sessions: [],

  _persistCurrentSession() {
    const { threadId, messages, userProfile, itinerary, routePlan, foodPlan, planningLog, alternativePlansCount, travelTitle, phase, sessions } = get();
    const title = deriveTitle(messages);
    const snapshot = {
      id: threadId,
      title,
      messages,
      userProfile,
      itinerary,
      routePlan,
      foodPlan,
      planningLog,
      alternativePlansCount,
      travelTitle,
      phase,
    };
    const idx = sessions.findIndex((s) => s.id === threadId);
    if (idx >= 0) {
      const next = [...sessions];
      next[idx] = snapshot;
      set({ sessions: next });
    } else {
      set({ sessions: [snapshot, ...sessions] });
    }
  },

  _applyResult(data) {
    const updates = {};
    if (data.user_profile !== undefined) updates.userProfile = data.user_profile;
    if (data.route_plan !== undefined) updates.routePlan = data.route_plan;
    if (data.food_plan !== undefined) updates.foodPlan = data.food_plan;
    if (data.itinerary !== undefined) updates.itinerary = data.itinerary;
    if (data.planning_log !== undefined) updates.planningLog = data.planning_log;
    if (data.alternative_plans_count !== undefined) updates.alternativePlansCount = data.alternative_plans_count;
    if (data.travel_title !== undefined) updates.travelTitle = data.travel_title;
    set(updates);
  },

  _handleInterrupt(interruptType, interruptData) {
    switch (interruptType) {
      case "ask_missing": {
        set({ phase: "asking" });
        set((s) => ({
          messages: [
            ...s.messages,
            {
              role: "ai",
              content: interruptData.question || interruptData.message || "请补充更多信息",
              type: "text",
            },
          ],
        }));
        break;
      }

      case "preference_form": {
        set({ phase: "preference" });
        set((s) => ({
          messages: [
            ...s.messages,
            {
              role: "ai",
              content: interruptData.message || "请填写您的旅行偏好",
              type: "preference_form",
              data: interruptData.form || interruptData,
            },
          ],
        }));
        break;
      }

      default: {
        set({ phase: "asking" });
        set((s) => ({
          messages: [
            ...s.messages,
            {
              role: "ai",
              content: interruptData.message || interruptData.question || "请继续提供信息",
              type: "text",
            },
          ],
        }));
      }
    }
  },

  async _showProgressiveResult(data) {
    const logs = data.planning_log || [];

    await new Promise((r) => setTimeout(r, 300));
    useAgent.setState((s) => ({
      messages: [
        ...s.messages,
        {
          role: "ai",
          content: "规划进行中…",
          type: "planning_log",
          data: logs,
        },
      ],
    }));

    await new Promise((r) => setTimeout(r, logs.length * 400 + 800));

    useAgent.setState((s) => ({
      messages: [
        ...s.messages,
        {
          role: "ai",
          content: "✨ 已为你规划好最佳路线，美食也已穿插进行程，请查看下方概览",
          type: "text",
        },
      ],
    }));

    await new Promise((r) => setTimeout(r, 400));
    useAgent.setState({ phase: "overview" });
    useAgent.setState((s) => ({
      messages: [
        ...s.messages,
        {
          role: "ai",
          content: "方案概览",
          type: "route_overview",
          data: {
            route_plan: data.route_plan || s.routePlan,
            food_plan: data.food_plan || s.foodPlan,
            itinerary: data.itinerary || s.itinerary,
            alternative_plans_count: data.alternative_plans_count ?? s.alternativePlansCount,
          },
        },
      ],
    }));
  },

  confirmPlan() {
    const { routePlan, foodPlan, itinerary, alternativePlansCount, threadId, userProfile, travelTitle } = useAgent.getState();
    const destination =
      userProfile?.destination ||
      routePlan?.destination ||
      (itinerary && Object.values(itinerary)[0]?.items?.find((i) => i.type === "poi")?.name) ||
      "";
    const dayCount = itinerary ? Object.keys(itinerary).length : 0;
    const title = travelTitle || (destination ? `${destination}的${dayCount}天漫行` : "旅行规划");
    useAgent.setState((s) => ({
      messages: [
        ...s.messages,
        {
          role: "ai",
          content: "🎉 详细攻略已打包好，快点击下方卡片开启旅程吧！",
          type: "plan_card",
          data: {
            route_plan: routePlan,
            food_plan: foodPlan,
            itinerary: itinerary,
            alternative_plans_count: alternativePlansCount,
            travel_title: title,
          },
        },
      ],
      travelTitle: title,
      phase: "confirmed",
    }));
    useAgent.getState()._persistCurrentSession();
  },

  async sendMessage(input) {
    if (!input.trim()) return;
    const { threadId, messages, isLoading } = get();
    if (isLoading) return;

    const userMsg = { role: "user", content: input, type: "text" };
    set({
      messages: [...messages, userMsg],
      isLoading: true,
      phase: "asking",
    });

    try {
      const data = await apiPost("/api/chat", {
        thread_id: threadId,
        user_input: input,
      });

      if (data.user_profile) set({ userProfile: data.user_profile });

      if (data.interrupted) {
        get()._handleInterrupt(data.interrupt_type, data.interrupt_data);
      } else {
        get()._applyResult(data);
        await get()._showProgressiveResult(data);
      }
    } catch (err) {
      set((s) => ({
        messages: [
          ...s.messages,
          { role: "ai", content: `请求失败: ${err.message}`, type: "text" },
        ],
        phase: "idle",
      }));
    } finally {
      set({ isLoading: false });
      get()._persistCurrentSession();
    }
  },

  async resumeFlow(response) {
    const { threadId, isLoading } = get();
    if (isLoading) return;

    set({ isLoading: true });

    try {
      const data = await apiPost("/api/resume", {
        thread_id: threadId,
        response,
      });

      if (data.user_profile) set({ userProfile: data.user_profile });

      if (data.interrupted) {
        get()._handleInterrupt(data.interrupt_type, data.interrupt_data);
      } else {
        get()._applyResult(data);
        await get()._showProgressiveResult(data);
      }
    } catch (err) {
      set((s) => ({
        messages: [
          ...s.messages,
          { role: "ai", content: `恢复失败: ${err.message}`, type: "text" },
        ],
      }));
    } finally {
      set({ isLoading: false });
      get()._persistCurrentSession();
    }
  },

  async switchPlan(planIndex) {
    const { threadId, isLoading } = get();
    if (isLoading) return;

    set({ isLoading: true });

    try {
      const data = await apiPost("/api/replace_plan", {
        thread_id: threadId,
        plan_index: planIndex,
      });

      get()._applyResult(data);
      set({ phase: "overview" });

      set((s) => ({
        messages: [
          ...s.messages,
          {
            role: "ai",
            content: "🔄 已为您切换到新方案",
            type: "text",
          },
          {
            role: "ai",
            content: "完整路线概览",
            type: "route_overview",
            data: {
              route_plan: data.route_plan || s.routePlan,
              food_plan: data.food_plan || s.foodPlan,
              itinerary: data.itinerary || s.itinerary,
              alternative_plans_count: data.alternative_plans_count ?? s.alternativePlansCount,
            },
          },
        ],
      }));
    } catch (err) {
      set((s) => ({
        messages: [
          ...s.messages,
          { role: "ai", content: `切换方案失败: ${err.message}`, type: "text" },
        ],
      }));
    } finally {
      set({ isLoading: false });
      get()._persistCurrentSession();
    }
  },

  newSession() {
    const { threadId, messages, sessions } = get();

    if (messages.length > 0) {
      const title = deriveTitle(messages);
      const snapshot = {
        id: threadId,
        title,
        messages,
        userProfile: get().userProfile,
        itinerary: get().itinerary,
        routePlan: get().routePlan,
        foodPlan: get().foodPlan,
        planningLog: get().planningLog,
        alternativePlansCount: get().alternativePlansCount,
        travelTitle: get().travelTitle,
        phase: get().phase,
      };
      const idx = sessions.findIndex((s) => s.id === threadId);
      let next;
      if (idx >= 0) {
        next = [...sessions];
        next[idx] = snapshot;
      } else {
        next = [snapshot, ...sessions];
      }
      set({ sessions: next });
    }

    set({
      threadId: generateThreadId(),
      messages: [],
      userProfile: null,
      itinerary: null,
      routePlan: null,
      foodPlan: null,
      planningLog: [],
      alternativePlansCount: 0,
      travelTitle: "",
      phase: "idle",
      isLoading: false,
    });
  },

  switchSession(targetThreadId) {
    const { threadId, messages, sessions } = get();

    if (messages.length > 0) {
      const title = deriveTitle(messages);
      const snapshot = {
        id: threadId,
        title,
        messages,
        userProfile: get().userProfile,
        itinerary: get().itinerary,
        routePlan: get().routePlan,
        foodPlan: get().foodPlan,
        planningLog: get().planningLog,
        alternativePlansCount: get().alternativePlansCount,
        travelTitle: get().travelTitle,
        phase: get().phase,
      };
      const idx = sessions.findIndex((s) => s.id === threadId);
      let next;
      if (idx >= 0) {
        next = [...sessions];
        next[idx] = snapshot;
      } else {
        next = [snapshot, ...sessions];
      }
      set({ sessions: next });
    }

    const target = get().sessions.find((s) => s.id === targetThreadId);
    if (target) {
      set({
        threadId: target.id,
        messages: target.messages || [],
        userProfile: target.userProfile || null,
        itinerary: target.itinerary || null,
        routePlan: target.routePlan || null,
        foodPlan: target.foodPlan || null,
        planningLog: target.planningLog || [],
        alternativePlansCount: target.alternativePlansCount || 0,
        travelTitle: target.travelTitle || "",
        phase: target.phase || "idle",
        isLoading: false,
      });
    }
  },
}));

export default useAgent;
