import { Star, Clock, MapPin, Ticket } from "lucide-react";

function hashCode(str) {
  return str.split("").reduce((a, c) => a + c.charCodeAt(0), 0);
}

function getMockRanking(name) {
  const s = hashCode(name);
  return `${name.replace(/[市省区县]/g, "").slice(0, 2)}必游景点 第${(s % 10) + 1}名`;
}

function getMockTicketPrice(name) {
  const s = hashCode(name);
  return 60 + (s % 100) + 30;
}

function getMockOpenTime(name) {
  const s = hashCode(name);
  const times = [
    "08:00-17:30",
    "08:30-18:00",
    "09:00-17:00",
    "07:30-18:30",
    "08:00-22:00",
    "全天开放",
  ];
  return times[s % times.length];
}

function getMockRating(name) {
  const s = hashCode(name);
  return 4.0 + (s % 10) / 10 + (s % 5) / 10;
}

const POI_IMAGE_URL = "https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=400&h=500&fit=crop";

export default function PoiCard({ poi, onClick }) {
  const imageUrl = POI_IMAGE_URL;
  const ticketPrice = poi.ticket_price || getMockTicketPrice(poi.name);
  const openTime = poi.open_time || getMockOpenTime(poi.name);
  const rating = poi.rating && poi.rating > 0 ? poi.rating : getMockRating(poi.name);

  return (
    <div
      className="bg-white rounded-2xl shadow-sm overflow-hidden cursor-pointer active:scale-[0.98] transition-transform"
      onClick={onClick}
    >
      <div className="flex p-2 gap-2">
        <div className="w-24 h-28 flex-shrink-0 rounded-xl overflow-hidden">
          <img
            src={imageUrl}
            alt={poi.name}
            className="w-full h-full object-cover"
          />
        </div>
        <div className="flex-1 flex flex-col justify-between min-w-0 py-0.5 overflow-hidden">
          <div className="min-w-0 overflow-hidden">
            <h3 className="font-black text-navy text-sm leading-tight truncate" style={{ fontWeight: 900 }}>
              {poi.name}
            </h3>
            <span className="inline-flex items-center gap-0.5 bg-amber-50 text-amber-800 text-[10px] font-bold rounded-full px-2 py-0.5 mt-1">
              🏆 {getMockRanking(poi.name)}
            </span>
            <div className="flex flex-col gap-0.5 mt-1.5 text-[11px] text-gray-500">
              <span className="flex items-center gap-1">
                <Clock size={11} className="text-gray-400 flex-shrink-0" />
                <span className="truncate">{openTime}</span>
              </span>
              {poi.duration != null && (
                <span className="flex items-center gap-1">
                  <MapPin size={11} className="text-gray-400 flex-shrink-0" />
                  建议{poi.duration}h
                </span>
              )}
              <span className="flex items-center gap-1">
                <Star size={11} className="text-meituan-yellow flex-shrink-0 fill-meituan-yellow" />
                {rating.toFixed(1)}
              </span>
            </div>
          </div>
          <div className="flex items-center justify-between mt-1.5">
            <span className="text-[10px] text-gray-400 truncate mr-1">
              美团特惠门票 <span className="text-navy font-bold">¥{ticketPrice}</span> 起
            </span>
            <span className="bg-meituan-yellow text-navy text-[10px] font-bold rounded-full px-2.5 py-1 flex items-center gap-0.5 shrink-0">
              <Ticket size={10} />
              查看订票服务
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
