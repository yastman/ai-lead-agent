import { Phone } from 'lucide-react'
import { TelegramIcon, WhatsAppIcon } from './icons'

const CONTACT_METHOD_OPTIONS = [
  { id: 'phone', label: 'Звонок', Icon: Phone },
  { id: 'whatsapp', label: 'WhatsApp', Icon: WhatsAppIcon },
  { id: 'telegram', label: 'Telegram', Icon: TelegramIcon },
]

export const ContactMethodSelector = ({ selectedMethod, onSelect }) => (
  <div className="space-y-2 pt-1">
    <label className="text-[12px] text-gray-400 font-medium ml-1">Удобный способ связи:</label>
    <div className="flex space-x-2">
      {CONTACT_METHOD_OPTIONS.map(({ id, label, Icon }) => (
        <button
          key={id}
          type="button"
          onClick={() => onSelect(id)}
          className={`flex-1 flex items-center justify-center space-x-1.5 py-2.5 rounded border transition-all duration-200 group ${
            selectedMethod === id
              ? 'border-[#d4b465] bg-[#d4b465]/10 text-white shadow-[0_0_10px_rgba(212,180,101,0.15)]'
              : 'border-[#3e4a5d] text-gray-400 hover:text-gray-200 hover:border-gray-500 bg-transparent'
          }`}
        >
          <Icon size={14} />
          <span className="text-[10px] sm:text-[11px] font-medium tracking-wide">{label}</span>
        </button>
      ))}
    </div>
  </div>
)
