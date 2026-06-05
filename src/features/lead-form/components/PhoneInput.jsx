import { ChevronDown } from 'lucide-react'
import { PHONE_COUNTRY } from '../constants'
import { BulgariaFlag } from './icons'

export const PhoneInput = ({ value, error, colors, onChange }) => (
  <div className="relative">
    <div
      className="flex items-end border-b focus-within:border-white transition-colors pb-0.5"
      style={{ borderColor: error ? colors.error : colors.inputBorder }}
    >
      <div className="flex items-center space-x-2 pb-2.5 pr-3 cursor-pointer">
        <BulgariaFlag />
        <span className="text-white text-[15px] font-medium">{PHONE_COUNTRY.dialCode}</span>
        <ChevronDown size={14} className="text-gray-400 mt-0.5" />
      </div>
      <input
        type="tel"
        name="phone"
        value={value}
        onChange={onChange}
        placeholder="Телефон"
        className="w-full bg-transparent text-white placeholder-gray-400 py-2.5 focus:outline-none text-[15px] font-light"
      />
    </div>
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
