import { useState, useRef, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import {
  Plus,
  Clock,
  Send,
  ChevronDown,
  ChevronUp,
  X,
  MapPin,
  Utensils,
  ArrowRight,
  Sparkles,
  Calendar,
  Users,
  Gauge,
  Wallet,
  Palette,
  UtensilsCrossed,
  MessageCircle,
  Check,
  Star,
} from "lucide-react";
import useAgent from "../hooks/useAgent";

const PREFERENCE_FIELDS = [
  { key: "month", label: "出行月份", icon: Calendar, options: ["1月","2月","3月","4月","5月","6月","7月","8月","9月","10月","11月","12月"] },
  { key: "type", label: "出行类型", icon: Users, options: ["个人","朋友","情侣","家庭"] },
  { key: "rhythm", label: "旅行节奏", icon: Gauge, options: ["悠闲","正常","特种兵"] },
  { key: "budget", label: "预算水平", icon: Wallet, options: ["低","中","高"] },
  { key: "style", label: "景点风格", icon: Palette, options: ["热门必去","便捷转场"] },
  { key: "food", label: "美食偏好", icon: UtensilsCrossed, options: ["口味优先","不想排队","距离优先"] },
];

const LOG_EMOJI_MAP = [
  [/检索词/, "🔍"],
  [/景点频数|白天|时长|转移|贪心|加权|路线规划/, "🗺️"],
  [/时间段|扇形|LLM|评分|套餐|美食推荐|行程合并/, "🍜"],
  [/方案替换/, "🔄"],
];

const animatedLogKeys = new Set();

function getLogEmoji(text) {
  for (const [re, emoji] of LOG_EMOJI_MAP) {
    if (re.test(text)) return emoji;
  }
  return "📌";
}

function PreferenceFormMessage({ data, onConfirm, onSkip }) {
  const [selected, setSelected] = useState({});

  const toggle = (key, value) => {
    setSelected((prev) => ({
      ...prev,
      [key]: prev[key] === value ? undefined : value,
    }));
  };

  const handleConfirm = () => {
    const preferences = {};
    for (const field of PREFERENCE_FIELDS) {
      if (selected[field.key]) {
        preferences[field.key] = selected[field.key];
      }
    }
    onConfirm(preferences);
  };

  return (
    <div className="bg-white rounded-2xl shadow-sm p-4 w-full">
      <div className="flex items-center gap-2 mb-3">
        <span className="text-lg">📝</span>
        <span className="font-black text-navy text-sm">请填写您的旅行偏好</span>
      </div>
      <div className="space-y-3">
        {PREFERENCE_FIELDS.map((field) => {
          const Icon = field.icon;
          return (
            <div key={field.key}>
              <div className="flex items-center gap-1.5 mb-1.5 text-xs font-bold text-navy">
                <Icon size={12} className="text-meituan-yellow" />
                {field.label}
              </div>
              <div className="flex flex-wrap gap-1.5">
                {field.options.map((opt) => (
                  <button
                    key={opt}
                    onClick={() => toggle(field.key, opt)}
                    className={`px-3 py-1 rounded-full text-xs font-bold transition-all ${
                      selected[field.key] === opt
                        ? "bg-meituan-yellow text-navy shadow-sm"
                        : "bg-cream-gray text-gray-500"
                    }`}
                  >
                    {opt}
                  </button>
                ))}
              </div>
            </div>
          );
        })}
      </div>
      <div className="flex gap-3 mt-4">
        <button
          onClick={onSkip}
          className="flex-1 py-2 rounded-full text-xs font-bold bg-cream-gray text-gray-500 active:scale-95 transition-transform"
        >
          忽略
        </button>
        <button
          onClick={handleConfirm}
          className="flex-1 py-2 rounded-full text-xs font-bold bg-meituan-yellow text-navy active:scale-95 transition-transform"
        >
          确认
        </button>
      </div>
    </div>
  );
}

function PlanningLogMessage({ data }) {
  const [collapsed, setCollapsed] = useState(false);
  const [visibleCount, setVisibleCount] = useState(0);
  const logs = data || [];

  const logKey = logs.length > 0 ? logs.slice(0, 3).join("|") : "";

  useEffect(() => {
    if (logs.length === 0) return;
    if (animatedLogKeys.has(logKey)) {
      setVisibleCount(logs.length);
      return;
    }
    setVisibleCount(0);
    const timers = [];
    for (let i = 0; i < logs.length; i++) {
      timers.push(setTimeout(() => setVisibleCount(i + 1), i * 400));
    }
    const done = setTimeout(() => { animatedLogKeys.add(logKey); }, logs.length * 400 + 100);
    timers.push(done);
    return () => timers.forEach(clearTimeout);
  }, [logs.length, logKey]);

  return (
    <div className="bg-white rounded-2xl shadow-sm p-3 w-full">
      <button
        className="flex items-center justify-between w-full"
        onClick={() => setCollapsed(!collapsed)}
      >
        <span className="text-xs font-bold text-navy flex items-center gap-1.5">
          <Sparkles size={12} className="text-meituan-yellow" />
          {visibleCount < logs.length ? "规划进行中…" : "规划完成"}
        </span>
        {collapsed ? <ChevronDown size={14} className="text-gray-400" /> : <ChevronUp size={14} className="text-gray-400" />}
      </button>
      {!collapsed && (
        <div className="space-y-1 mt-2">
          {logs.slice(0, visibleCount).map((log, idx) => (
            <div
              key={idx}
              className="flex items-start gap-1.5 text-xs text-gray-400 animate-fade-in-up"
            >
              <span className="flex-shrink-0 w-4 h-4 rounded-full bg-cream-gray flex items-center justify-center text-[10px] font-bold text-navy">
                {idx + 1}
              </span>
              <span>
                {getLogEmoji(log)} {log}
              </span>
            </div>
          ))}
          {visibleCount < logs.length && (
            <div className="flex items-center gap-1.5 text-xs text-gray-300 pl-5">
              <span className="w-1.5 h-1.5 rounded-full bg-meituan-yellow animate-pulse-dot" />
              <span className="w-1.5 h-1.5 rounded-full bg-meituan-yellow animate-pulse-dot" style={{ animationDelay: "0.2s" }} />
              <span className="w-1.5 h-1.5 rounded-full bg-meituan-yellow animate-pulse-dot" style={{ animationDelay: "0.4s" }} />
            </div>
          )}
        </div>
      )}
    </div>
  );
}

const POI_POPUP_IMAGE = "https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=400&h=500&fit=crop";
const FOOD_POPUP_IMAGE = "https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=400&h=500&fit=crop";

function DetailPopup({ item, type, onClose }) {
  if (!item) return null;

  const imageUrl = type === "poi" ? POI_POPUP_IMAGE : FOOD_POPUP_IMAGE;
  const name = item.name || item;

  const s = name.split("").reduce((a, c) => a + c.charCodeAt(0), 0);
  const mockOpenTime = ["08:00-17:30","08:30-18:00","09:00-17:00","07:30-18:30","08:00-22:00","全天开放"][s % 6];
  const mockRating = (4.0 + (s % 10) / 10 + (s % 5) / 10).toFixed(1);
  const mockRanking = `${name.replace(/[市省区县]/g,"").slice(0,2)}必游景点 第${(s%10)+1}名`;
  const mockTicket = 60 + (s % 100) + 30;
  const queueLabels = ["低","中","高"];
  const mockQueue = queueLabels[s % 3];

  return (
    <div
      className="fixed inset-0 z-[999] flex items-center justify-center bg-black/40"
      onClick={onClose}
    >
      <div
        className="bg-white rounded-3xl shadow-lg w-[85vw] max-w-xs overflow-hidden animate-fade-in-up"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="relative w-full h-32">
          <img
            src={imageUrl}
            alt={name}
            className="w-full h-full object-cover"
          />
          <button
            onClick={onClose}
            className="absolute top-2 right-2 w-7 h-7 rounded-full bg-black/30 flex items-center justify-center text-white active:scale-95 transition-transform"
          >
            <X size={14} />
          </button>
        </div>
        <div className="p-3.5">
          <h3 className="font-black text-sm text-navy" style={{ fontWeight: 900 }}>{name}</h3>

          {type === "poi" && (
            <>
              <span className="inline-flex items-center gap-0.5 bg-amber-50 text-amber-800 text-[10px] font-bold rounded-full px-2 py-0.5 mt-1">
                🏆 {mockRanking}
              </span>
              <div className="flex flex-col gap-0.5 mt-1.5 text-[11px] text-gray-500">
                <span className="flex items-center gap-1">
                  <Clock size={11} className="text-gray-400 flex-shrink-0" />
                  {item.open_time || mockOpenTime}
                </span>
                {item.duration != null && (
                  <span className="flex items-center gap-1">
                    <MapPin size={11} className="text-gray-400 flex-shrink-0" />
                    建议{item.duration}h
                  </span>
                )}
                <span className="flex items-center gap-1">
                  <Star size={11} className="text-meituan-yellow flex-shrink-0 fill-meituan-yellow" />
                  {item.rating && item.rating > 0 ? item.rating.toFixed(1) : mockRating}
                </span>
              </div>
              <div className="flex items-center justify-between mt-2">
                <span className="text-[10px] text-gray-400">
                  美团特惠门票 <span className="text-navy font-bold">¥{item.ticket_price || mockTicket}</span> 起
                </span>
              </div>
            </>
          )}

          {type === "food" && (
            <>
              {item.cuisine_category && (
                <span className="bg-cream-gray text-navy text-[10px] font-bold rounded-full px-2 py-0.5 mt-1 inline-block">
                  {item.cuisine_category}
                </span>
              )}
              <div className="flex flex-col gap-0.5 mt-1.5 text-[11px] text-gray-500">
                <span className="flex items-center gap-1">
                  <Star size={11} className="text-meituan-yellow flex-shrink-0 fill-meituan-yellow" />
                  {item.rating && item.rating > 0 ? item.rating.toFixed(1) : mockRating}
                </span>
                {item.avg_price != null && item.avg_price > 0 && (
                  <span className="flex items-center gap-1">
                    <Wallet size={11} className="text-gray-400 flex-shrink-0" />
                    人均 ¥{item.avg_price}
                  </span>
                )}
                {item.open_time && (
                  <span className="flex items-center gap-1">
                    <Clock size={11} className="text-gray-400 flex-shrink-0" />
                    <span className="truncate">{item.open_time}</span>
                  </span>
                )}
                <span className="flex items-center gap-1">
                  <Users size={11} className="text-gray-400 flex-shrink-0" />
                  <span className={`text-[10px] font-bold px-1.5 py-0 rounded-full ${
                    mockQueue === "低" ? "bg-green-100 text-green-700" :
                    mockQueue === "中" ? "bg-amber-100 text-amber-700" :
                    "bg-red-100 text-red-700"
                  }`}>
                    排队{item.queue_label || mockQueue}
                  </span>
                </span>
              </div>
              <div className="mt-2">
                <span className="text-[10px] text-gray-400">
                  美团团购 <span className="text-navy font-bold">¥{item.avg_price ? Math.round(item.avg_price * 0.7) : 58}</span> 起
                </span>
              </div>
            </>
          )}

          {item.intro && (
            <p className="text-[10px] text-gray-400 mt-2 leading-relaxed border-t border-gray-100 pt-2">
              {item.intro}
            </p>
          )}
        </div>
      </div>
    </div>
  );
}

function toDayList(obj) {
  if (!obj) return [];
  if (Array.isArray(obj)) return obj;
  return Object.keys(obj)
    .sort()
    .map((k) => obj[k]);
}

function extractFoods(dayFood) {
  if (!dayFood) return [];
  if (Array.isArray(dayFood)) return dayFood;
  return Object.values(dayFood)
    .map((v) => {
      if (v && v.recommended) {
        return v.recommended;
      }
      return v;
    })
    .filter((v) => v && v.name);
}

function RouteOverviewMessage({ data, onConfirm, onModifyPreference, onSwitchPlan }) {
  const [popup, setPopup] = useState(null);

  const routePlanDays = toDayList(data?.route_plan);
  const foodPlanDays = toDayList(data?.food_plan);

  const maxDays = Math.max(routePlanDays.length, foodPlanDays.length);
  const days = [];
  for (let i = 0; i < maxDays; i++) {
    days.push({
      day: i + 1,
      pois: routePlanDays[i]?.pois || routePlanDays[i]?.spots || [],
      foods: extractFoods(foodPlanDays[i]),
    });
  }

  return (
    <div className="bg-white rounded-2xl shadow-sm p-4 w-full">
      <div className="flex items-center gap-2 mb-3">
        <span className="text-lg">🗺️</span>
        <span className="font-black text-navy text-sm">方案概览</span>
      </div>

      <div className="space-y-3">
        {days.map((day) => (
          <div key={day.day} className="flex gap-2">
            <div className="flex-shrink-0">
              <span className="inline-block bg-navy text-white text-[10px] font-bold rounded-full px-2.5 py-0.5">
                Day {day.day}
              </span>
            </div>
            <div className="flex-1 space-y-1 min-w-0">
              <div className="flex items-center gap-0.5 flex-wrap">
                <MapPin size={10} className="text-meituan-yellow flex-shrink-0" />
                {day.pois.map((poi, idx) => (
                  <span key={idx} className="flex items-center gap-0.5">
                    {idx > 0 && <ArrowRight size={8} className="text-gray-300" />}
                    <button
                      onClick={() => setPopup({ item: poi, type: "poi" })}
                      className="text-xs font-bold text-navy underline decoration-meituan-yellow decoration-2 underline-offset-2 active:opacity-70 transition-opacity"
                    >
                      {poi.name || poi}
                    </button>
                  </span>
                ))}
                {day.pois.length === 0 && (
                  <span className="text-xs text-gray-300">—</span>
                )}
              </div>
              {day.foods.length > 0 && (
                <div className="flex items-center gap-0.5 flex-wrap">
                  <Utensils size={10} className="text-meituan-yellow flex-shrink-0" />
                  {day.foods.map((food, idx) => (
                    <span key={idx} className="flex items-center gap-0.5">
                      {idx > 0 && <span className="text-gray-300 text-[8px]">·</span>}
                      <button
                        onClick={() => setPopup({ item: food, type: "food" })}
                        className="text-xs text-gray-500 underline decoration-gray-300 underline-offset-2 active:opacity-70 transition-opacity"
                      >
                        {food.name || food}
                      </button>
                    </span>
                  ))}
                </div>
              )}
            </div>
          </div>
        ))}
      </div>

      <div className="flex gap-2 mt-4">
        <button
          onClick={onConfirm}
          className="flex-1 py-2 rounded-full text-xs font-bold bg-meituan-yellow text-navy active:scale-95 transition-transform"
        >
          确认方案
        </button>
        <button
          onClick={onModifyPreference}
          className="flex-1 py-2 rounded-full text-xs font-bold bg-cream-gray text-gray-500 active:scale-95 transition-transform"
        >
          偏好修改
        </button>
        <button
          onClick={onSwitchPlan}
          className="flex-1 py-2 rounded-full text-xs font-bold bg-cream-gray text-gray-500 active:scale-95 transition-transform"
        >
          换一批
        </button>
      </div>

      {popup && (
        <DetailPopup
          item={popup.item}
          type={popup.type}
          onClose={() => setPopup(null)}
        />
      )}
    </div>
  );
}

function PlanCardMessage({ data, threadId }) {
  const navigate = useNavigate();

  const rp = data?.route_plan;
  const dayCount = rp
    ? Array.isArray(rp)
      ? rp.length
      : Object.keys(rp).length
    : 0;
  const destination = data?.itinerary?.destination || "";
  const travelTitle = data?.travel_title || destination || "旅行规划";

  return (
    <div
      onClick={() => navigate(`/plan/${threadId}`)}
      className="bg-gradient-to-br from-meituan-yellow to-meituan-yellow-dark rounded-2xl p-4 w-full cursor-pointer active:scale-[0.98] transition-transform shadow-sm"
    >
      <div className="flex items-center gap-2 mb-1">
        <span className="text-lg">🎉</span>
        <span className="font-black text-navy text-sm">{travelTitle}</span>
      </div>
      <p className="text-navy/70 text-xs font-bold">
        {destination && `${destination} · `}{dayCount > 0 ? `${dayCount}天行程` : "行程规划"}
      </p>
      <div className="flex justify-end mt-2">
        <span className="bg-navy text-white text-xs font-bold rounded-full px-4 py-1 flex items-center gap-1">
          查看详情
          <ArrowRight size={12} />
        </span>
      </div>
    </div>
  );
}

function ChatBubble({ msg, threadId, onResumeFlow, onSwitchPlan, onShowPreferenceForm, onConfirmPlan }) {
  const isUser = msg.role === "user";

  if (isUser) {
    return (
      <div className="flex justify-end">
        <div className="bg-meituan-yellow text-navy rounded-2xl rounded-br-sm px-3.5 py-2 max-w-[75%] shadow-sm">
          <p className="text-xs font-bold whitespace-pre-wrap">{msg.content}</p>
        </div>
      </div>
    );
  }

  switch (msg.type) {
    case "preference_form":
      return (
        <div className="flex justify-start w-full">
          <PreferenceFormMessage
            data={msg.data}
            onConfirm={(preferences) => onResumeFlow({ preferences })}
            onSkip={() => onResumeFlow("skip")}
          />
        </div>
      );

    case "planning_log":
      return (
        <div className="flex justify-start w-full">
          <PlanningLogMessage data={msg.data} />
        </div>
      );

    case "route_overview":
      return (
        <div className="flex justify-start w-full">
          <RouteOverviewMessage
            data={msg.data}
            onConfirm={onConfirmPlan}
            onModifyPreference={onShowPreferenceForm}
            onSwitchPlan={() => onSwitchPlan(0)}
          />
        </div>
      );

    case "plan_card":
      return (
        <div className="flex justify-start w-full">
          <PlanCardMessage data={msg.data} threadId={threadId} />
        </div>
      );

    default:
      return (
        <div className="flex justify-start">
          <div className="bg-white rounded-2xl rounded-bl-sm px-3.5 py-2 max-w-[80%] shadow-sm">
            <p className="text-xs text-navy whitespace-pre-wrap leading-relaxed">{msg.content}</p>
          </div>
        </div>
      );
  }
}

function HistoryDrawer({ open, sessions, currentThreadId, onSelect, onClose, onNew }) {
  if (!open) return null;

  return (
    <div className="absolute inset-0 z-50 flex" onClick={onClose}>
      <div className="absolute inset-0 bg-black/30" />
      <div
        className="relative ml-auto w-[75vw] max-w-xs h-full bg-cream-gray animate-fade-in-up overflow-y-auto"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="p-4">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-black text-navy text-base">历史记录</h2>
            <button onClick={onClose} className="text-gray-400 active:scale-95 transition-transform">
              <X size={18} />
            </button>
          </div>
          <button
            onClick={() => { onNew(); onClose(); }}
            className="w-full bg-meituan-yellow text-navy font-bold rounded-full py-2 text-xs mb-3 active:scale-95 transition-transform flex items-center justify-center gap-1.5"
          >
            <Plus size={14} />
            新对话
          </button>
          <div className="space-y-2">
            {sessions.length === 0 && (
              <p className="text-center text-gray-400 text-xs py-8">暂无历史记录</p>
            )}
            {sessions.map((s) => (
              <button
                key={s.id}
                onClick={() => { onSelect(s.id); onClose(); }}
                className={`w-full text-left bg-white rounded-xl p-3 shadow-sm active:scale-[0.98] transition-transform ${
                  s.id === currentThreadId ? "ring-2 ring-meituan-yellow" : ""
                }`}
              >
                <p className="font-bold text-navy text-xs truncate">{s.title || "新会话"}</p>
                <p className="text-[10px] text-gray-400 mt-0.5">
                  {s.messages?.length || 0} 条消息
                </p>
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

export default function AssistantHome() {
  const [activeTab, setActiveTab] = useState("plan");
  const [input, setInput] = useState("");
  const [historyOpen, setHistoryOpen] = useState(false);
  const [showPreferenceForm, setShowPreferenceForm] = useState(false);
  const chatEndRef = useRef(null);
  const inputRef = useRef(null);

  const {
    messages,
    phase,
    isLoading,
    sendMessage,
    resumeFlow,
    switchPlan,
    confirmPlan,
    newSession,
    sessions,
    switchSession,
    threadId,
  } = useAgent();

  const scrollToBottom = useCallback(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages, scrollToBottom]);

  useEffect(() => {
    if (activeTab === "plan" && !isLoading) {
      setTimeout(() => inputRef.current?.focus(), 100);
    }
  }, [activeTab, isLoading]);

  useEffect(() => {
    if (messages.length === 0 && phase === "idle") {
      useAgent.setState((s) => ({
        messages: [
          {
            role: "ai",
            content: "👋嗨！我是你的出行管家，告诉我你想去哪里玩吧~",
            type: "text",
          },
        ],
      }));
    }
  }, []);

  const handleSend = () => {
    if (!input.trim() || isLoading) return;
    sendMessage(input.trim());
    setInput("");
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleResumeFlow = (response) => {
    resumeFlow(response);
  };

  const handleSwitchPlan = (index) => {
    switchPlan(index);
  };

  const handleShowPreferenceForm = () => {
    setShowPreferenceForm(true);
  };

  const savedPlans = sessions.filter(
    (s) => s.phase === "overview" || s.itinerary || s.routePlan
  );

  const preferenceFormMessage = messages.find((m) => m.type === "preference_form");

  return (
    <div className="h-screen bg-cream-gray flex flex-col">
      <header className="bg-meituan-yellow flex-shrink-0">
        <div className="flex items-center justify-between px-4 py-3">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 bg-navy rounded-2xl flex items-center justify-center">
              <svg width="20" height="20" viewBox="0 0 100 100" fill="none">
                <circle cx="50" cy="50" r="45" fill="#FFC400"/>
                <path d="M35 25 C35 25, 25 40, 25 55 C25 65, 30 70, 35 70 C40 70, 40 60, 40 50 C40 40, 45 35, 55 35 C60 35, 65 38, 68 42" stroke="#0A1628" strokeWidth="10" strokeLinecap="round" fill="none"/>
                <line x1="55" y1="35" x2="55" y2="75" stroke="#0A1628" strokeWidth="10" strokeLinecap="round"/>
                <circle cx="72" cy="38" r="10" fill="#0A1628"/>
                <circle cx="74" cy="36" r="4" fill="#00A896"/>
              </svg>
            </div>
            <div>
              <h1 className="font-black text-navy text-sm leading-tight" style={{ fontWeight: 900 }}>途灵</h1>
              <p className="text-navy/50 text-[8px] font-bold tracking-wider leading-none">Touring</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => { newSession(); }}
              className="w-8 h-8 rounded-full bg-navy/10 flex items-center justify-center active:scale-90 transition-transform"
            >
              <Plus size={16} className="text-navy" />
            </button>
            <button
              onClick={() => setHistoryOpen(true)}
              className="w-8 h-8 rounded-full bg-navy/10 flex items-center justify-center active:scale-90 transition-transform"
            >
              <Clock size={16} className="text-navy" />
            </button>
          </div>
        </div>
        <div className="flex justify-center px-4 gap-2 pb-2">
          <button
            onClick={() => setActiveTab("plan")}
            className={`px-4 py-1 rounded-full text-xs font-bold transition-all ${
              activeTab === "plan"
                ? "bg-navy text-white"
                : "bg-navy/10 text-navy"
            }`}
          >
            智能规划
          </button>
          <button
            onClick={() => setActiveTab("my")}
            className={`px-4 py-1 rounded-full text-xs font-bold transition-all ${
              activeTab === "my"
                ? "bg-navy text-white"
                : "bg-navy/10 text-navy"
            }`}
          >
            我的方案
          </button>
        </div>
      </header>

      {activeTab === "plan" && (
        <div className="flex-1 flex flex-col min-h-0">
          <div className="flex-1 overflow-y-auto px-3 py-3 space-y-2.5">
            {messages.map((msg, idx) => (
              <div key={idx} className="animate-fade-in-up">
                <ChatBubble
                  msg={msg}
                  threadId={threadId}
                  onResumeFlow={handleResumeFlow}
                  onSwitchPlan={handleSwitchPlan}
                  onShowPreferenceForm={handleShowPreferenceForm}
                  onConfirmPlan={confirmPlan}
                />
              </div>
            ))}
            {isLoading && (
              <div className="flex justify-start">
                <div className="bg-white rounded-2xl px-3.5 py-2.5 shadow-sm">
                  <div className="flex items-center gap-1.5">
                    <span className="w-1.5 h-1.5 rounded-full bg-meituan-yellow animate-pulse-dot" />
                    <span className="w-1.5 h-1.5 rounded-full bg-meituan-yellow animate-pulse-dot" style={{ animationDelay: "0.2s" }} />
                    <span className="w-1.5 h-1.5 rounded-full bg-meituan-yellow animate-pulse-dot" style={{ animationDelay: "0.4s" }} />
                  </div>
                </div>
              </div>
            )}
            <div ref={chatEndRef} />
          </div>

          {showPreferenceForm && preferenceFormMessage && (
            <div className="flex-shrink-0 border-t border-gray-100 bg-white rounded-t-2xl p-4 shadow-[0_-4px_20px_rgba(0,0,0,0.06)]">
              <div className="flex items-center justify-between mb-2">
                <span className="font-black text-navy text-sm">偏好修改</span>
                <button
                  onClick={() => setShowPreferenceForm(false)}
                  className="text-gray-400 active:scale-95 transition-transform"
                >
                  <X size={16} />
                </button>
              </div>
              <PreferenceFormMessage
                data={preferenceFormMessage.data}
                onConfirm={(preferences) => {
                  setShowPreferenceForm(false);
                  resumeFlow({ preferences });
                }}
                onSkip={() => setShowPreferenceForm(false)}
              />
            </div>
          )}

          <div className="flex-shrink-0 bg-white border-t border-gray-100 px-3 py-2.5">
            <div className="flex items-center gap-2">
              <input
                ref={inputRef}
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="告诉我你想去哪里玩~"
                disabled={isLoading}
                className="flex-1 bg-cream-gray rounded-full px-4 py-2 text-xs text-navy placeholder-gray-400 outline-none focus:ring-2 focus:ring-meituan-yellow/50 transition-shadow disabled:opacity-50"
              />
              <button
                onClick={handleSend}
                disabled={isLoading || !input.trim()}
                className="w-9 h-9 rounded-full bg-meituan-yellow flex items-center justify-center active:scale-90 transition-transform disabled:opacity-40 disabled:active:scale-100"
              >
                <Send size={16} className="text-navy" />
              </button>
            </div>
          </div>
        </div>
      )}

      {activeTab === "my" && (
        <div className="flex-1 overflow-y-auto px-3 py-3">
          {savedPlans.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-16">
              <MessageCircle size={40} className="text-gray-300 mb-3" />
              <p className="text-gray-400 text-xs">暂无已保存的方案</p>
              <p className="text-gray-300 text-[10px] mt-1">去智能规划中创建你的第一个方案吧</p>
            </div>
          ) : (
            <div className="space-y-2.5">
              {savedPlans.map((s) => (
                <PlanCardMessage
                  key={s.id}
                  data={{
                    route_plan: s.routePlan,
                    food_plan: s.foodPlan,
                    itinerary: s.itinerary,
                    travel_title: s.travelTitle,
                  }}
                  threadId={s.id}
                />
              ))}
            </div>
          )}
        </div>
      )}

      <HistoryDrawer
        open={historyOpen}
        sessions={sessions}
        currentThreadId={threadId}
        onSelect={switchSession}
        onClose={() => setHistoryOpen(false)}
        onNew={newSession}
      />
    </div>
  );
}
