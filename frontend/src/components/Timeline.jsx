export default function Timeline({ dayLabel, children }) {
  return (
    <div className="flex w-full">
      <div className="flex flex-col items-center mr-3 flex-shrink-0">
        <div className="bg-navy text-white rounded-full px-3 py-1 text-xs font-black whitespace-nowrap">
          {dayLabel}
        </div>
        <div className="flex-1 border-l border-dashed border-gray-300 min-h-[24px] w-0" />
      </div>
      <div className="flex-1 min-w-0 pb-6">
        <div className="border-b border-gray-200 mb-3" />
        {children}
      </div>
    </div>
  );
}
