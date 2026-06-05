export const RequestPurposeSelector = ({ options, selectedPurpose, onSelect }) => (
  <div className="space-y-2 pt-1">
    <label className="text-[12px] text-gray-400 font-medium ml-1">Цель обращения:</label>
    <div className="flex flex-wrap gap-2">
      {options.map((option) => (
        <button
          key={option.id}
          type="button"
          onClick={() => onSelect(option.id)}
          className={`px-3 py-2 rounded border transition-all duration-200 ${
            selectedPurpose === option.id
              ? 'border-[#d4b465] bg-[#d4b465]/10 text-white shadow-[0_0_10px_rgba(212,180,101,0.15)]'
              : 'border-[#3e4a5d] text-gray-400 hover:text-gray-200 hover:border-gray-500 bg-transparent'
          }`}
        >
          <span className="text-[10px] sm:text-[11px] font-medium tracking-wide">
            {option.label}
          </span>
        </button>
      ))}
    </div>
  </div>
)
