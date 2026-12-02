import { Solar } from 'lunar-javascript'

export function lunarLabel(date = new Date()) {
  try {
    const lunar = Solar.fromDate(date).getLunar()
    return `${lunar.getYearInGanZhi()}年${lunar.getMonthInChinese()}月${lunar.getDayInChinese()}`
  } catch {
    return ''
  }
}

const WEATHER = {
  0: { text: '晴', icon: 'fa-sun' },
  1: { text: '大部晴朗', icon: 'fa-cloud-sun' },
  2: { text: '多云', icon: 'fa-cloud-sun' },
  3: { text: '阴', icon: 'fa-cloud' },
  45: { text: '雾', icon: 'fa-smog' },
  48: { text: '雾凇', icon: 'fa-smog' },
  51: { text: '小毛毛雨', icon: 'fa-cloud-rain' },
  53: { text: '毛毛雨', icon: 'fa-cloud-rain' },
  55: { text: '大毛毛雨', icon: 'fa-cloud-showers-heavy' },
  61: { text: '小雨', icon: 'fa-cloud-rain' },
  63: { text: '中雨', icon: 'fa-cloud-rain' },
  65: { text: '大雨', icon: 'fa-cloud-showers-heavy' },
  71: { text: '小雪', icon: 'fa-snowflake' },
  73: { text: '中雪', icon: 'fa-snowflake' },
  75: { text: '大雪', icon: 'fa-snowflake' },
  77: { text: '雪粒', icon: 'fa-snowflake' },
  80: { text: '阵雨', icon: 'fa-cloud-sun-rain' },
  81: { text: '强阵雨', icon: 'fa-cloud-showers-heavy' },
  82: { text: '暴雨', icon: 'fa-cloud-showers-heavy' },
  85: { text: '阵雪', icon: 'fa-snowflake' },
  86: { text: '强阵雪', icon: 'fa-snowflake' },
  95: { text: '雷阵雨', icon: 'fa-cloud-bolt' },
  96: { text: '雷阵雨伴冰雹', icon: 'fa-cloud-bolt' },
  99: { text: '强雷暴伴冰雹', icon: 'fa-cloud-bolt' },
}

export function weatherInfo(code) {
  return WEATHER[Number(code)] || { text: '天气', icon: 'fa-cloud-sun' }
}
