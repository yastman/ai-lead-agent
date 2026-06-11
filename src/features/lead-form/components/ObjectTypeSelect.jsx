const OPTIONS = [
  { value: 'apartment', label: 'Квартира' },
  { value: 'house', label: 'Будинок' },
  { value: 'commercial', label: 'Комерція' },
]

export const ObjectTypeSelect = ({ value, colors, onChange }) => {
  return (
    <div>
      <select
        name="object_type"
        value={value}
        onChange={onChange}
        className="w-full bg-transparent border-b text-white text-[13px] py-1 focus:outline-none focus:border-white transition-colors font-light appearance-none cursor-pointer"
        style={{ borderColor: colors.inputBorder }}
      >
        <option value="" style={{ backgroundColor: colors.modalBg }}>
          Тип об'єкта
        </option>
        {OPTIONS.map((opt) => (
          <option key={opt.value} value={opt.value} style={{ backgroundColor: colors.modalBg }}>
            {opt.label}
          </option>
        ))}
      </select>
    </div>
  )
}
