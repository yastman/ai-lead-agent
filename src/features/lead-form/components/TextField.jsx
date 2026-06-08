/**
 * Single-line text input used across the lead form.
 * Extracted to remove the repeated input markup (DRY) and keep the error
 * styling/rendering consistent for every field.
 */
export const TextField = ({ type = 'text', name, value, placeholder, error, colors, onChange }) => (
  <div className="relative">
    <input
      type={type}
      name={name}
      value={value}
      onChange={onChange}
      placeholder={placeholder}
      className="w-full bg-transparent border-b text-white placeholder-gray-400 py-2.5 focus:outline-none focus:border-white transition-colors text-[15px] font-light"
      style={{ borderColor: error ? colors.error : colors.inputBorder }}
    />
    {error && (
      <p
        className="absolute top-full mt-1 left-0 text-[11px] font-normal tracking-wide"
        style={{ color: colors.error }}
      >
        {error}
      </p>
    )}
  </div>
)
