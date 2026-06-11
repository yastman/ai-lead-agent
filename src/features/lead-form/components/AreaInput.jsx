export const AreaInput = ({ value, colors, onChange }) => {
  return (
    <div>
      <input
        type="number"
        name="area"
        value={value}
        onChange={onChange}
        placeholder="Площа, м²"
        min="1"
        step="0.1"
        className="w-full bg-transparent border-b text-white placeholder-gray-400 text-[13px] py-1 focus:outline-none focus:border-white transition-colors font-light"
        style={{ borderColor: colors.inputBorder }}
      />
    </div>
  )
}
