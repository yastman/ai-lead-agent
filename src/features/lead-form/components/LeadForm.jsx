import { X } from 'lucide-react'
import { useState } from 'react'
import { FORM_COLORS } from '../constants'
import { useLeadForm } from '../hooks/useLeadForm'
import { AreaInput } from './AreaInput'
import { ConsentCheckbox } from './ConsentCheckbox'
import { FormStatus } from './FormStatus'
import { InterestSelect } from './InterestSelect'
import { ObjectTypeSelect } from './ObjectTypeSelect'
import { PhoneInput } from './PhoneInput'
import { TextField } from './TextField'

export const LeadForm = () => {
  const [isOpen, setIsOpen] = useState(true)
  const {
    isChecked,
    setIsChecked,
    formData,
    errors,
    isSubmitting,
    submissionStatus,
    debugInfo,
    draftStatus,
    handleInputChange,
    handleSubmit,
  } = useLeadForm()

  const colors = FORM_COLORS

  if (!isOpen) return null

  return (
    <>
      <style>
        {`
          @import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@300;400;500;600;700&display=swap');
          .font-montserrat { font-family: 'Montserrat', sans-serif; }

          input:-webkit-autofill,
          textarea:-webkit-autofill {
            -webkit-text-fill-color: white;
            -webkit-box-shadow: 0 0 0px 1000px #151e2f inset;
            transition: background-color 5000s ease-in-out 0s;
          }

          textarea::-webkit-scrollbar { width: 4px; }
          textarea::-webkit-scrollbar-thumb {
            background-color: #2a3446;
            border-radius: 4px;
          }
        `}
      </style>

      <div className="min-h-screen bg-gray-900 flex items-center justify-center p-4 font-montserrat">
        <div
          className="relative w-full max-w-[480px] text-white shadow-2xl rounded-lg border overflow-hidden"
          style={{ backgroundColor: colors.modalBg, borderColor: colors.borderLight }}
        >
          <div className="relative z-10 flex flex-col h-full">
            <div
              className="flex justify-between items-center px-8 py-7 border-b"
              style={{ borderColor: colors.borderLight }}
            >
              <h2 className="text-[22px] font-bold tracking-wide uppercase leading-none text-white">
                Швидка консультація
              </h2>
              <button
                type="button"
                onClick={() => setIsOpen(false)}
                aria-label="Закрити форму"
                className="text-gray-400 hover:text-white transition-colors cursor-pointer"
              >
                <X size={24} strokeWidth={1.5} />
              </button>
            </div>

            <div className="px-8 pt-8 pb-10 space-y-7">
              <div className="space-y-5">
                <p className="text-gray-200 text-[15px] font-normal">
                  Отримайте відповіді на всі питання
                </p>

                <div className="flex items-center space-x-4">
                  <div className="relative">
                    <div
                      className="w-[52px] h-[52px] rounded-full overflow-hidden border-2"
                      style={{ borderColor: colors.borderLight }}
                    >
                      <img
                        src="https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?ixlib=rb-4.0.3&auto=format&fit=crop&w=200&q=80"
                        alt="Алиса"
                        className="w-full h-full object-cover"
                      />
                    </div>
                    <div
                      className="absolute bottom-0 right-0 w-3.5 h-3.5 rounded-full border-[3px]"
                      style={{ backgroundColor: colors.greenStatus, borderColor: colors.modalBg }}
                    ></div>
                  </div>

                  <div
                    className="px-4 py-1.5 rounded-md text-[14px] font-medium text-gray-200"
                    style={{ backgroundColor: colors.borderLight }}
                  >
                    Алиса
                  </div>
                </div>
              </div>

              <form onSubmit={handleSubmit} className="space-y-6 mt-2">
                <TextField
                  name="name"
                  value={formData.name}
                  error={errors.name}
                  colors={colors}
                  onChange={handleInputChange}
                  placeholder="Ваше ім'я"
                />

                <TextField
                  type="email"
                  name="email"
                  value={formData.email}
                  error={errors.email}
                  colors={colors}
                  onChange={handleInputChange}
                  placeholder="E-mail"
                />

                <PhoneInput
                  value={formData.phone}
                  error={errors.phone}
                  colors={colors}
                  onChange={handleInputChange}
                />

                <TextField
                  name="company"
                  value={formData.company}
                  colors={colors}
                  onChange={handleInputChange}
                  placeholder="Назва компанії"
                />

                <TextField
                  name="budget"
                  value={formData.budget}
                  colors={colors}
                  onChange={handleInputChange}
                  placeholder="Бюджет, наприклад 3000 USD"
                />

                <ObjectTypeSelect
                  value={formData.object_type}
                  colors={colors}
                  onChange={handleInputChange}
                />

                <AreaInput value={formData.area} colors={colors} onChange={handleInputChange} />

                <div>
                  <label className="block text-white text-[15px] font-medium mb-3">
                    Що цікавить:
                  </label>
                  <InterestSelect value={formData.interest} onChange={handleInputChange} />
                </div>

                <div className="pt-2 relative">
                  <label
                    htmlFor="message"
                    className="block text-white text-[15px] font-medium mb-2"
                  >
                    Повідомлення:
                  </label>
                  <textarea
                    id="message"
                    name="message"
                    value={formData.message}
                    onChange={handleInputChange}
                    rows={4}
                    placeholder="Опишіть вашу задачу: що потрібно автоматизувати, з якими системами інтегрувати, який очікуваний результат."
                    className="w-full bg-transparent border-b text-white placeholder-gray-400 text-[13px] leading-[1.6] py-1 focus:outline-none focus:border-white transition-colors resize-none font-light block"
                    style={{ borderColor: colors.inputBorder }}
                  ></textarea>
                </div>

                <div className="pt-2">
                  <ConsentCheckbox
                    checked={isChecked}
                    colors={colors}
                    onToggle={() => setIsChecked(!isChecked)}
                  />

                  <div className="flex justify-center">
                    <button
                      type="submit"
                      className={`bg-white font-semibold rounded-full py-4 px-12 text-[14px] tracking-[0.1em] transition-colors uppercase w-full sm:w-auto shadow-lg cursor-pointer ${
                        isSubmitting ? 'opacity-70 cursor-not-allowed' : 'hover:bg-gray-100'
                      }`}
                      style={{ color: '#151e2f' }}
                      disabled={isSubmitting}
                    >
                      {isSubmitting ? 'Відправка...' : 'Надіслати'}
                    </button>
                  </div>
                  <FormStatus
                    submissionStatus={submissionStatus}
                    draftStatus={draftStatus}
                    debugInfo={debugInfo}
                  />
                </div>
              </form>
            </div>
          </div>
        </div>
      </div>
    </>
  )
}
