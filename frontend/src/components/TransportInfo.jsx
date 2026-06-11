import { Navigation, Send } from "lucide-react";

export default function TransportInfo({ transport }) {
  const amapMode = transport.mode === "walking" ? "walk" : "car";

  const navUrl =
    transport.from_lat && transport.from_lng && transport.to_lat && transport.to_lng
      ? `https://uri.amap.com/navigation?from=${transport.from_lng},${transport.from_lat}&to=${transport.to_lng},${transport.to_lat}&mode=${amapMode}`
      : null;

  return (
    <div className="ml-0 flex items-center gap-2 bg-gray-50 rounded-xl px-3 py-2 border border-gray-100">
      <Send size={14} className="text-gray-400 shrink-0" />
      <span className="text-xs text-gray-500 truncate">
        {transport.display}
      </span>
      {navUrl && (
        <a
          href={navUrl}
          target="_blank"
          rel="noopener noreferrer"
          className="ml-auto shrink-0"
          onClick={(e) => e.stopPropagation()}
        >
          <span className="inline-flex items-center gap-1 bg-white text-blue-500 text-[10px] font-bold rounded-full px-2.5 py-1 border border-blue-400 active:scale-95 transition-transform">
            <Navigation size={10} />
            导航
          </span>
        </a>
      )}
    </div>
  );
}
