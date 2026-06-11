import { useState, useEffect, Fragment } from "react";
import { useParams, useNavigate } from "react-router-dom";
import {
  ArrowLeft,
  Share2,
  Send,
  Star,
  Clock,
  MapPin,
  Trophy,
  X,
  Utensils,
  QrCode,
  Ticket,
  Sparkles,
  Save,
  Navigation,
  Users,
  Wallet,
} from "lucide-react";
import useAgent from "../hooks/useAgent";
import Timeline from "../components/Timeline";
import PoiCard from "../components/PoiCard";
import FoodCard from "../components/FoodCard";
import TransportInfo from "../components/TransportInfo";

function hashCode(str) {
  return str.split("").reduce((a, c) => a + c.charCodeAt(0), 0);
}

function getMockTickets(name) {
  const s = hashCode(name);
  return [
    { type: "学生票", price: 30 + (s % 30) },
    { type: "成人票", price: 60 + (s % 50) },
    { type: "儿童票", price: 15 + (s % 25) },
    { type: "优待票", price: 35 + (s % 30) },
  ];
}

function getMockDescription(name) {
  return `${name}是一处极具特色的旅游胜地，融合了自然风光与人文底蕴。景区内环境优美，设施完善，是休闲游玩的绝佳选择。建议预留充足时间，细细品味每一处景致，感受独特的地域文化与自然魅力。`;
}

function getMockRanking(name) {
  const s = hashCode(name);
  return `同城热门 No.${(s % 20) + 1}`;
}

function PoiDetailModal({ poi, onClose }) {
  if (!poi) return null;
  const tickets = getMockTickets(poi.name);

  return (
    <div
      className="absolute inset-0 z-50 flex items-end justify-center"
      onClick={onClose}
    >
      <div className="absolute inset-0 bg-black/40" />
      <div
        className="relative bg-white w-full rounded-t-3xl p-5 pb-8 animate-fade-in-up max-h-[85vh] overflow-y-auto"
        onClick={(e) => e.stopPropagation()}
      >
        <button
          onClick={onClose}
          className="absolute top-4 right-4 p-1.5 rounded-full bg-gray-100 text-gray-500 active:scale-95 transition-transform"
        >
          <X size={16} />
        </button>

        <h2 className="font-black text-lg text-navy pr-10">{poi.name}</h2>

        <div className="flex flex-wrap items-center gap-2 mt-2 text-xs">
          {poi.rating != null && (
            <span className="flex items-center gap-0.5 text-meituan-yellow font-bold">
              <Star size={12} className="fill-meituan-yellow" />
              {poi.rating.toFixed(1)}
            </span>
          )}
          <span className="flex items-center gap-1 text-navy font-bold bg-meituan-yellow/15 rounded-full px-2 py-0.5 text-[10px]">
            <Trophy size={10} className="text-meituan-yellow" />
            {getMockRanking(poi.name)}
          </span>
          {poi.open_time && (
            <span className="flex items-center gap-0.5 text-gray-500">
              <Clock size={12} />
              {poi.open_time}
            </span>
          )}
          {poi.duration != null && (
            <span className="flex items-center gap-0.5 text-gray-500">
              <MapPin size={12} />
              建议{poi.duration}h
            </span>
          )}
        </div>

        <p className="mt-3 text-xs text-gray-600 leading-relaxed">
          {getMockDescription(poi.name)}
        </p>

        <div className="mt-4">
          <div className="flex items-center gap-2 mb-2">
            <Ticket size={14} className="text-meituan-yellow" />
            <span className="font-black text-navy text-xs">美团购票</span>
          </div>
          <div className="space-y-1.5">
            {tickets.map((t) => (
              <div
                key={t.type}
                className="flex items-center justify-between bg-cream-gray rounded-xl px-3 py-2.5"
              >
                <div className="flex items-center gap-2">
                  <span className="text-xs text-navy font-bold">{t.type}</span>
                  <span className="font-black text-navy">
                    <span className="text-[10px]">¥</span>
                    {t.price}
                    <span className="text-[10px] font-normal text-gray-400 ml-0.5">
                      起
                    </span>
                  </span>
                </div>
                <button className="bg-meituan-yellow text-navy text-xs font-bold rounded-full px-4 py-1 active:scale-95 transition-transform">
                  订购
                </button>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

function FoodDealModal({ food, onClose }) {
  if (!food) return null;

  const queueColorMap = {
    低: "bg-green-500 text-white",
    中: "bg-meituan-yellow text-navy",
    高: "bg-red-500 text-white",
  };

  return (
    <div
      className="absolute inset-0 z-50 flex items-end justify-center"
      onClick={onClose}
    >
      <div className="absolute inset-0 bg-black/40" />
      <div
        className="relative bg-white w-full rounded-t-3xl p-5 pb-8 animate-fade-in-up max-h-[85vh] overflow-y-auto"
        onClick={(e) => e.stopPropagation()}
      >
        <button
          onClick={onClose}
          className="absolute top-4 right-4 p-1.5 rounded-full bg-gray-100 text-gray-500 active:scale-95 transition-transform"
        >
          <X size={16} />
        </button>

        <h2 className="font-black text-lg text-navy pr-10">{food.name}</h2>

        <div className="flex flex-wrap items-center gap-2 mt-2 text-xs">
          {food.rating != null && (
            <span className="flex items-center gap-0.5 text-meituan-yellow font-bold">
              <Star size={12} className="fill-meituan-yellow" />
              {food.rating.toFixed(1)}
            </span>
          )}
          {food.avg_price != null && (
            <span className="text-gray-500">人均¥{food.avg_price}</span>
          )}
          {food.open_time && (
            <span className="flex items-center gap-0.5 text-gray-500">
              <Clock size={12} />
              {food.open_time}
            </span>
          )}
          {food.queue_label && (
            <span
              className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                queueColorMap[food.queue_label] || "bg-gray-400 text-white"
              }`}
            >
              排队{food.queue_label}
            </span>
          )}
        </div>

        <div className="mt-4">
          <div className="flex items-center gap-2 mb-2">
            <Utensils size={14} className="text-meituan-yellow" />
            <span className="font-black text-navy text-xs">美团团购</span>
          </div>
          {food.meituan_deals?.length > 0 ? (
            <div className="space-y-1.5">
              {food.meituan_deals.map((deal, i) => (
                <div
                  key={i}
                  className="flex items-center justify-between bg-cream-gray rounded-xl px-3 py-2.5"
                >
                  <div className="flex-1 min-w-0 mr-2">
                    <span className="text-xs text-navy font-bold truncate block">
                      {deal.title}
                    </span>
                    <span className="font-black text-navy mt-0.5">
                      <span className="text-[10px]">¥</span>
                      {deal.price}
                      {deal.original_price && (
                        <span className="text-[10px] font-normal text-gray-400 line-through ml-1">
                          ¥{deal.original_price}
                        </span>
                      )}
                    </span>
                  </div>
                  <button className="bg-meituan-yellow text-navy text-xs font-bold rounded-full px-4 py-1 shrink-0 active:scale-95 transition-transform">
                    订购
                  </button>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-gray-400 text-xs">暂无团购信息</p>
          )}
        </div>
      </div>
    </div>
  );
}

function ShareModal({ summaryTitle, summaryInfo, days, onClose }) {
  return (
    <div
      className="absolute inset-0 z-50 flex items-center justify-center p-4"
      onClick={onClose}
    >
      <div className="absolute inset-0 bg-black/40" />
      <div
        className="relative bg-white rounded-3xl p-5 w-full max-w-sm animate-fade-in-up"
        onClick={(e) => e.stopPropagation()}
      >
        <button
          onClick={onClose}
          className="absolute top-3 right-3 p-1.5 rounded-full bg-gray-100 text-gray-500 active:scale-95 transition-transform"
        >
          <X size={16} />
        </button>

        <div className="bg-cream-gray rounded-2xl p-4">
          <div className="flex items-center gap-2 mb-2">
            <div className="w-8 h-8 bg-meituan-yellow rounded-full flex items-center justify-center shrink-0">
              <Share2 size={14} className="text-navy" />
            </div>
            <div>
              <h3 className="font-black text-navy text-sm leading-tight">
                {summaryTitle}
              </h3>
              <p className="text-[10px] text-gray-500 mt-0.5">{summaryInfo}</p>
            </div>
          </div>

          <div className="space-y-2 mt-3">
            {days.map((day, i) => (
              <div key={i}>
                <div className="text-[10px] font-black text-navy mb-0.5">
                  Day {i + 1}
                </div>
                <div className="text-[10px] text-gray-600 leading-relaxed">
                  {day.items
                    ?.filter((item) => item.type === "poi")
                    .map((item) => item.name)
                    .join(" → ")}
                </div>
              </div>
            ))}
          </div>

          <div className="mt-4 flex flex-col items-center">
            <div className="w-24 h-24 bg-white rounded-xl flex items-center justify-center border-2 border-dashed border-gray-300">
              <QrCode size={40} className="text-gray-300" />
            </div>
            <p className="text-[10px] text-gray-400 mt-1.5">扫码查看完整行程</p>
          </div>
        </div>

        <div className="mt-3 flex justify-center">
          <button
            className="bg-meituan-yellow text-navy font-bold rounded-full px-6 py-2 text-xs active:scale-95 transition-transform"
            onClick={() => {
              if (navigator.share) {
                navigator.share({
                  title: summaryTitle,
                  text: summaryInfo,
                });
              }
            }}
          >
            分享给好友
          </button>
        </div>
      </div>
    </div>
  );
}

export default function PlanDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const {
    itinerary,
    routePlan,
    foodPlan,
    userProfile,
    sendMessage,
    threadId,
    sessions,
    switchSession,
    travelTitle,
  } = useAgent();

  const [selectedPoi, setSelectedPoi] = useState(null);
  const [selectedFood, setSelectedFood] = useState(null);
  const [showShare, setShowShare] = useState(false);
  const [aiInput, setAiInput] = useState("");
  const [savedToast, setSavedToast] = useState(false);

  useEffect(() => {
    window.scrollTo(0, 0);
  }, []);

  useEffect(() => {
    if (id && threadId !== id) {
      const target = sessions.find((s) => s.id === id);
      if (target) switchSession(id);
    }
  }, [id]);

  useEffect(() => {
    if (savedToast) {
      const timer = setTimeout(() => setSavedToast(false), 2000);
      return () => clearTimeout(timer);
    }
  }, [savedToast]);

  const days = itinerary
    ? Object.entries(itinerary)
        .sort(([a], [b]) => a.localeCompare(b))
        .map(([key, data]) => ({ key, ...data }))
    : [];

  const dayCount = days.length;

  const destination =
    userProfile?.destination ||
    routePlan?.destination ||
    (days.length > 0 && days[0].items?.find((i) => i.type === "poi")?.name) ||
    "";

  const peopleCount = userProfile?.people_count || userProfile?.people || 2;

  const avgItemsPerDay =
    dayCount > 0
      ? days.reduce((sum, d) => sum + (d.items?.length || 0), 0) / dayCount
      : 0;

  const pace =
    userProfile?.pace ||
    (avgItemsPerDay > 4
      ? "特种兵节奏"
      : avgItemsPerDay > 3
        ? "紧凑高效"
        : avgItemsPerDay > 2
          ? "悠闲舒适"
          : "深度体验");

  const displayTitle = travelTitle || (destination ? `${destination}的${dayCount}天漫行` : "旅行规划");
  const summaryInfo = `${destination} · ${dayCount}天${peopleCount}人 · ${pace}`;

  const handleSave = () => {
    const planData = {
      id: id || threadId,
      itinerary,
      routePlan,
      foodPlan,
      userProfile,
      savedAt: new Date().toISOString(),
    };
    const existing = JSON.parse(localStorage.getItem("saved_plans") || "[]");
    const idx = existing.findIndex((p) => p.id === planData.id);
    if (idx >= 0) {
      existing[idx] = planData;
    } else {
      existing.push(planData);
    }
    localStorage.setItem("saved_plans", JSON.stringify(existing));
    setSavedToast(true);
  };

  const handleAiSubmit = () => {
    const text = aiInput.trim();
    if (!text) return;
    sendMessage(text);
    setAiInput("");
    navigate("/");
  };

  const handleAiKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleAiSubmit();
    }
  };

  return (
    <div className="h-screen bg-cream-gray relative overflow-hidden flex flex-col">
      <header className="sticky top-0 z-40 bg-meituan-yellow">
        <div className="flex items-center justify-between px-3 py-2">
          <div className="flex items-center gap-2">
            <button
              onClick={() => {
                navigate(-1);
                setTimeout(() => {
                  const chatContainer = document.querySelector(".overflow-y-auto");
                  if (chatContainer) chatContainer.scrollTop = chatContainer.scrollHeight;
                }, 100);
              }}
              className="p-1.5 rounded-full active:scale-95 transition-transform"
            >
              <ArrowLeft size={20} className="text-navy" />
            </button>
            <div className="flex items-center gap-1.5">
              <div className="w-7 h-7 bg-navy rounded-2xl flex items-center justify-center">
                <svg width="18" height="18" viewBox="0 0 100 100" fill="none">
                  <circle cx="50" cy="50" r="45" fill="#FFC400"/>
                  <path d="M35 25 C35 25, 25 40, 25 55 C25 65, 30 70, 35 70 C40 70, 40 60, 40 50 C40 40, 45 35, 55 35 C60 35, 65 38, 68 42" stroke="#0A1628" strokeWidth="10" strokeLinecap="round" fill="none"/>
                  <line x1="55" y1="35" x2="55" y2="75" stroke="#0A1628" strokeWidth="10" strokeLinecap="round"/>
                  <circle cx="72" cy="38" r="10" fill="#0A1628"/>
                  <circle cx="74" cy="36" r="4" fill="#00A896"/>
                </svg>
              </div>
              <div>
                <h1 className="font-black text-navy text-sm leading-tight" style={{ fontWeight: 900 }}>
                  途灵
                </h1>
                <p className="text-navy/50 text-[8px] font-bold tracking-wider leading-none">
                  Touring
                </p>
              </div>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={handleSave}
              className="bg-navy text-meituan-yellow text-[10px] font-bold rounded-full px-3 py-1.5 flex items-center gap-1 active:scale-95 transition-transform"
            >
              <Save size={10} />
              保存
            </button>
            <button
              onClick={() => setShowShare(true)}
              className="bg-white text-navy text-[10px] font-bold rounded-full px-3 py-1.5 flex items-center gap-1 active:scale-95 transition-transform border border-navy/10"
            >
              <Share2 size={10} />
              分享
            </button>
          </div>
        </div>
      </header>

      <main className="flex-1 overflow-y-auto pb-20 px-3">
        <div className="bg-[#FFC400] rounded-[32px] p-5 mt-3 shadow-sm">
          <div className="flex items-start justify-between">
            <span className="bg-navy text-meituan-yellow text-[10px] font-bold rounded-full px-2.5 py-0.5 inline-block">
              途灵尊享定制
            </span>
          </div>
          <h2 className="font-black text-navy text-xl mt-3 leading-tight" style={{ fontWeight: 900 }}>
            {displayTitle}
          </h2>
          <div className="flex items-center gap-1.5 mt-2 text-navy/60 text-xs">
            <MapPin size={12} />
            <span>{summaryInfo}</span>
          </div>
        </div>

        {days.length > 0 ? (
          <div className="mt-4 space-y-4">
            {days.map((day, dayIdx) => (
              <Timeline key={day.key} dayLabel={`Day ${dayIdx + 1}`}>
                <div className="space-y-2">
                  {day.items?.map((item, itemIdx) => (
                    <Fragment key={itemIdx}>
                      {item.type === "poi" ? (
                        <PoiCard
                          poi={item}
                          onClick={() => setSelectedPoi(item)}
                        />
                      ) : (
                        <FoodCard
                          food={item}
                          onClick={() => setSelectedFood(item)}
                        />
                      )}
                      {day.transports?.[itemIdx] && (
                        <TransportInfo transport={day.transports[itemIdx]} />
                      )}
                    </Fragment>
                  ))}
                </div>
              </Timeline>
            ))}
          </div>
        ) : (
          <div className="text-center py-16">
            <div className="w-14 h-14 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-3">
              <MapPin size={24} className="text-gray-300" />
            </div>
            <p className="text-gray-400 text-xs">暂无行程数据</p>
            <button
              onClick={() => navigate("/")}
              className="mt-3 bg-meituan-yellow text-navy text-xs font-bold rounded-full px-5 py-1.5 active:scale-95 transition-transform"
            >
              返回助手
            </button>
          </div>
        )}
      </main>

      <div className="absolute bottom-0 left-0 right-0 z-40 bg-white border-t border-gray-100 px-3 py-2">
        <div className="max-w-md mx-auto flex items-center gap-2 bg-cream-gray rounded-full px-3 py-1.5">
          <Sparkles size={14} className="text-meituan-yellow shrink-0" />
          <input
            type="text"
            value={aiInput}
            onChange={(e) => setAiInput(e.target.value)}
            onKeyDown={handleAiKeyDown}
            placeholder="告诉 AI 调整行程..."
            className="flex-1 bg-transparent text-xs text-navy placeholder-gray-400 outline-none min-w-0"
          />
          <button
            onClick={handleAiSubmit}
            disabled={!aiInput.trim()}
            className={`p-1.5 rounded-full shrink-0 transition-transform active:scale-95 ${
              aiInput.trim()
                ? "bg-meituan-yellow text-navy"
                : "bg-gray-200 text-gray-400"
            }`}
          >
            <Send size={14} />
          </button>
        </div>
      </div>

      {selectedPoi && (
        <PoiDetailModal
          poi={selectedPoi}
          onClose={() => setSelectedPoi(null)}
        />
      )}

      {selectedFood && (
        <FoodDealModal
          food={selectedFood}
          onClose={() => setSelectedFood(null)}
        />
      )}

      {showShare && (
        <ShareModal
          summaryTitle={displayTitle}
          summaryInfo={summaryInfo}
          days={days}
          onClose={() => setShowShare(false)}
        />
      )}

      {savedToast && (
        <div className="absolute top-16 left-1/2 -translate-x-1/2 z-50 bg-navy text-white text-xs font-bold px-4 py-2 rounded-full shadow-lg animate-fade-in-up">
          ✓ 方案已保存
        </div>
      )}
    </div>
  );
}
