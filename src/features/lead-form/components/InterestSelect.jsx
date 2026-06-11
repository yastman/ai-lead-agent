const OPTIONS = [
  { value: 'smart_home', label: 'Smart Home' },
  { value: 'electrical', label: 'Електрика' },
  { value: 'energy_independence', label: 'Енергонезалежність' },
  { value: 'wireless', label: 'Wireless' },
]

export const InterestSelect = ({ value = [], onChange }) => {
  const toggle = (tag) => {
    const next = value.includes(tag) ? value.filter((v) => v !== tag) : [...value, tag]
    onChange({ target: { name: 'interest', value: next } })
  }

  return (
    <div className="flex flex-wrap gap-2">
      {OPTIONS.map((opt) => {
        const isActive = value.includes(opt.value)
        return (
          <button
            key={opt.value}
            type="button"
            onClick={() => toggle(opt.value)}
            className={`px-3 py-1.5 rounded-full text-[12px] font-medium transition-colors cursor-pointer border ${
              isActive
                ? 'bg-white text-gray-900 border-white'
                : 'bg-transparent text-gray-300 border-gray-500 hover:border-white'
            }`}
          >
            {opt.label}
          </button>
        )
      })}
    </div>
  )
}
