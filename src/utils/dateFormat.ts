const DUE_DATE_PATTERN = /^(\d{4})-(\d{2})-(\d{2})(?: (\d{2}):(\d{2}))?$/

export function formatDueDate(value: string | null): string {
  if (!value) {
    return '未设置截止日期'
  }

  const parts = DUE_DATE_PATTERN.exec(value)
  if (!parts) {
    return '日期无效'
  }

  const [, yearText, monthText, dayText, hourText, minuteText] = parts
  const year = Number(yearText)
  const month = Number(monthText)
  const day = Number(dayText)
  const parsedDate = new Date(0)
  parsedDate.setFullYear(year, month - 1, day)
  parsedDate.setHours(0, 0, 0, 0)
  if (
    year < 1 ||
    Number.isNaN(parsedDate.getTime()) ||
    parsedDate.getFullYear() !== year ||
    parsedDate.getMonth() !== month - 1 ||
    parsedDate.getDate() !== day
  ) {
    return '日期无效'
  }

  if (hourText !== undefined && minuteText !== undefined) {
    const hour = Number(hourText)
    const minute = Number(minuteText)
    if (hour > 23 || minute > 59) {
      return '日期无效'
    }
  }

  const dateLabel = new Intl.DateTimeFormat('zh-CN', {
    month: 'short',
    day: 'numeric',
  }).format(parsedDate)
  return hourText === undefined
    ? dateLabel
    : `${dateLabel} ${hourText}:${minuteText}`
}
