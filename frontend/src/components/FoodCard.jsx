import { Star, Clock, Wallet, Users, Utensils } from "lucide-react";

const queueColorMap = {
  低: "bg-green-100 text-green-700",
  中: "bg-amber-100 text-amber-700",
  高: "bg-red-100 text-red-700",
};

const FOOD_IMAGE_URL = "https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=400&h=500&fit=crop";

export default function FoodCard({ food, onClick }) {
  const dealPrice =
    food.meituan_deals?.length > 0
      ? Math.min(...food.meituan_deals.map((d) => d.price))
      : null;

  const imageUrl = FOOD_IMAGE_URL;

  return (
    <div className="bg-white rounded-2xl shadow-sm overflow-hidden">
      <div className="flex p-2 gap-2">
        <div className="w-24 h-28 flex-shrink-0 rounded-xl overflow-hidden">
          <img
            src={imageUrl}
            alt={food.name}
            className="w-full h-full object-cover"
          />
        </div>
        <div className="flex-1 flex flex-col justify-between min-w-0 py-0.5 overflow-hidden">
          <div className="min-w-0 overflow-hidden">
            <h3 className="font-black text-navy text-sm leading-tight truncate" style={{ fontWeight: 900 }}>
              {food.name}
            </h3>
            {food.cuisine_category && (
              <span className="bg-cream-gray text-navy text-[10px] font-bold rounded-full px-2 py-0.5 mt-1 inline-block">
                {food.cuisine_category}
              </span>
            )}
            <div className="flex flex-col gap-0.5 mt-1.5 text-[11px] text-gray-500">
              {food.rating != null && food.rating > 0 && (
                <span className="flex items-center gap-1">
                  <Star size={11} className="text-meituan-yellow flex-shrink-0 fill-meituan-yellow" />
                  {food.rating.toFixed(1)}
                </span>
              )}
              {food.avg_price != null && food.avg_price > 0 && (
                <span className="flex items-center gap-1">
                  <Wallet size={11} className="text-gray-400 flex-shrink-0" />
                  人均 ¥{food.avg_price}
                </span>
              )}
              {food.open_time && (
                <span className="flex items-center gap-1">
                  <Clock size={11} className="text-gray-400 flex-shrink-0" />
                  <span className="truncate">{food.open_time}</span>
                </span>
              )}
              {food.queue_label && (
                <span className="flex items-center gap-1">
                  <Users size={11} className="text-gray-400 flex-shrink-0" />
                  <span
                    className={`text-[10px] font-bold px-1.5 py-0 rounded-full ${
                      queueColorMap[food.queue_label] || "bg-gray-100 text-gray-500"
                    }`}
                  >
                    排队{food.queue_label}
                  </span>
                </span>
              )}
            </div>
          </div>
          <div className="flex items-center justify-between mt-1.5">
            {dealPrice != null ? (
              <span className="text-[10px] text-gray-400 truncate mr-1">
                美团团购 <span className="text-navy font-bold">¥{dealPrice}</span> 起
              </span>
            ) : (
              <span className="text-[10px] text-gray-400">暂无团购</span>
            )}
            <button
              className="bg-meituan-yellow text-navy text-[10px] font-bold rounded-full px-2.5 py-1 flex items-center gap-0.5 shrink-0 active:scale-95 transition-transform"
              onClick={(e) => {
                e.stopPropagation();
                onClick?.();
              }}
            >
              <Utensils size={10} />
              订餐
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
