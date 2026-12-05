"""Shared settings for analyze.py and build.py.

Local, untracked overrides go in data/config.json:
  {"hq_tz": "Europe/London",                      # the clock your scheduler uses ("HQ time")
   "campaign_types": [["Webinar", "WEBINAR"], ...]} # (label, regex on the campaign title), first match wins
HQ_TZ in the environment beats the config file. Default is UTC."""
import json, os, re
from zoneinfo import ZoneInfo

_CFG = json.load(open('data/config.json')) if os.path.exists('data/config.json') else {}
HQ_TZ = os.environ.get('HQ_TZ') or _CFG.get('hq_tz') or 'UTC'
HQ = ZoneInfo(HQ_TZ)

TZ = {'Nigeria':'Africa/Lagos','Indonesia':'Asia/Jakarta','Thailand':'Asia/Bangkok','South Africa':'Africa/Johannesburg',
      'Malaysia':'Asia/Kuala_Lumpur','Japan':'Asia/Tokyo','Kenya':'Africa/Nairobi','India':'Asia/Kolkata','Pakistan':'Asia/Karachi',
      'Ghana':'Africa/Accra','Uganda':'Africa/Kampala','Viet Nam':'Asia/Ho_Chi_Minh','Vietnam':'Asia/Ho_Chi_Minh','Singapore':'Asia/Singapore',
      'Morocco':'Africa/Casablanca','Philippines':'Asia/Manila','South Korea':'Asia/Seoul','Korea, Republic of':'Asia/Seoul',
      'Mexico':'America/Mexico_City','Iraq':'Asia/Baghdad','Brazil':'America/Sao_Paulo','Colombia':'America/Bogota','Egypt':'Africa/Cairo',
      'Peru':'America/Lima','Ivory Coast':'Africa/Abidjan',"Cote D'Ivoire":'Africa/Abidjan','United Arab Emirates':'Asia/Dubai',
      'Tanzania':'Africa/Dar_es_Salaam','Tanzania, United Republic of':'Africa/Dar_es_Salaam','Rwanda':'Africa/Kigali','Zambia':'Africa/Lusaka',
      'Zimbabwe':'Africa/Harare','Botswana':'Africa/Gaborone','Cameroon':'Africa/Douala','Ethiopia':'Africa/Addis_Ababa','Brunei':'Asia/Brunei',
      'Brunei Darussalam':'Asia/Brunei','Taiwan':'Asia/Taipei','Hong Kong':'Asia/Hong_Kong','China':'Asia/Shanghai','Bangladesh':'Asia/Dhaka',
      'Sri Lanka':'Asia/Colombo','Jordan':'Asia/Amman','Saudi Arabia':'Asia/Riyadh','Kuwait':'Asia/Kuwait','Algeria':'Africa/Algiers',
      'Tunisia':'Africa/Tunis','Malawi':'Africa/Blantyre','Mozambique':'Africa/Maputo','Namibia':'Africa/Windhoek','Uzbekistan':'Asia/Tashkent',
      'Kazakhstan':'Asia/Almaty','Ecuador':'America/Guayaquil','Chile':'America/Santiago','Argentina':'America/Argentina/Buenos_Aires',
      'Costa Rica':'America/Costa_Rica','Guatemala':'America/Guatemala','Venezuela':'America/Caracas','Dominican Republic':'America/Santo_Domingo',
      'Senegal':'Africa/Dakar','Benin':'Africa/Porto-Novo','Togo':'Africa/Lome','Lebanon':'Asia/Beirut','Oman':'Asia/Muscat','Qatar':'Asia/Qatar',
      'Bahrain':'Asia/Bahrain','Cambodia':'Asia/Phnom_Penh','Mongolia':'Asia/Ulaanbaatar','Nepal':'Asia/Kathmandu','Turkey':'Europe/Istanbul'}

CANON = {'Vietnam': 'Viet Nam', 'Korea, Republic of': 'South Korea', 'Tanzania, United Republic of': 'Tanzania',
         'Brunei Darussalam': 'Brunei', "Cote D'Ivoire": 'Ivory Coast'}
canon = lambda c: CANON.get(c, c)

CAMPAIGN_TYPES = _CFG.get('campaign_types') or [
    ['Newsletter', r'NEWSLETTER|DIGEST|WEEKLY'],
    ['Event / webinar', r'WEBINAR|EVENT|SEMINAR'],
    ['Promotion', r'PROMO|SALE|OFFER|DISCOUNT'],
    ['Notice', r'NOTICE|HOLIDAY|UPDATE|CHANGE'],
]

def ctype(title):
    t = title.upper()
    for label, rx in CAMPAIGN_TYPES:
        if re.search(rx, t): return label
    return 'Other'
