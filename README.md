# Sardi Saathi

**Ek extra kambal, kisi ki poori sardi badal sakta hai.**

Sardi Saathi ek blanket aur garam kapdon ke donation ka platform hai.
Sardi me ek taraf hazaaron log khule me sote hain, aur dusri taraf hamare
gharon me extra kambal aur garam kapde pade rehte hain. Problem ye hai ki
dene wale aur lene wale ek dusre ko mil hi nahi paate. Sardi Saathi dono
ko jodta hai.

## Screenshots

| Home | Donations | Donate (Hindi) | Volunteer |
|---|---|---|---|
| ![Home](docs/screenshots/home.png) | ![Donations](docs/screenshots/donations.png) | ![Donate](docs/screenshots/donate-hindi.png) | ![Volunteer](docs/screenshots/volunteer.png) |

## Kaise kaam karta hai

1. **Donate list karo** — donor kambal, sweater, shawl, jacket, garam
   kapde, joote, moze ya dastane list karta hai: type, size, haalat,
   quantity, pickup area aur pickup ka time slot
   (subah / dopahar / shaam / raat). Photo lagana chahe to laga sakta hai.
2. **Volunteer pickup karta hai** — volunteer page par pending pickups ki
   list dikhti hai. Volunteer donor se collect karke "Collected" mark
   karta hai.
3. **Zarooratmand tak pahunchta hai** — zaroorat board par NGO, ashram aur
   parivar apni zaroorat likhte hain, taaki donation wahi jaaye jahan
   asli zaroorat hai. Pahunchane ke baad volunteer "Delivered" mark karta
   hai aur home page ka impact counter badh jaata hai.

## Features

- **Home page** — winter theme, khoj (search) bar, cheez ke hisaab se
  category tiles (Kambal / Sweater / Shawl / Jacket / Garam Kapde /
  Joote / Moze / Dastane), live
  impact counter (kul donations, collect hue, sahi haathon tak pahunche),
  haal ke donations photo wale cards me, aur zaroorat board ki jhalak.
- **Donate page** — poora form, pickup time slots, optional photo upload.
  Photo na lagao to cheez ki taiyaar tasveer card par dikhti hai.
- **Donations list** — saare donations photo wale cards me; khoj (cheez
  ya area se), category aur status (Pickup Baaki / Collect Hue /
  Pahunch Gaye) — teeno filter ek saath chalte hain.
- **Zaroorat board** — zaroorat post karna aur dusron ki zarooratein dekhna.
- **Volunteer page** — pending pickups ki list, Collected aur Delivered
  mark karne ke buttons.
- **Admin panel** — login ke baad dashboard counts, saare donations ka
  status badalna, zaroorat board sambhalna.
- **Mobile-first design** — phone par bottom navigation, bade aur saaf
  akshar, bilkul aasan bhasha.
- **9 bhashayein** — Hinglish (default), हिन्दी, English, मराठी, বাংলা,
  தமிழ், తెలుగు, ગુજરાતી aur ਪੰਜਾਬੀ. Pehli baar aane par bhasha chunne
  ka box aata hai; chuni hui bhasha cookie me yaad rehti hai aur header
  ke globe button se kabhi bhi badli ja sakti hai. Poori site — form,
  button, status, error message — chuni hui bhasha me dikhti hai.

## Tech

- **Backend:** Python + Flask
- **Database:** SQLite
- **Frontend:** Server-rendered HTML templates + plain CSS (koi framework
  nahi), mobile-first responsive design

## Apne computer par chalao

```bash
pip install -r requirements.txt
ADMIN_PASSWORD="apna-password-yahan" SECRET_KEY="koi-lambi-random-string" python app.py
```

Admin password aur secret key code me nahi hain — dono environment
variable se aate hain, isliye ye repo public rakhna surakshit hai.
`ADMIN_PASSWORD` set na karo to admin login band rahega.

Phir browser me kholo: <http://127.0.0.1:5000>

Pehli baar chalane par database (`sardi_saathi.db`) apne aap ban jaata hai
aur kuch donations aur zarooratein pehle se bhari milti hain, taaki har
page par kuch dikhe.

## Project structure

```
sardi-saathi/
├── app.py               # poora backend — routes, database, seed data
├── i18n.py              # 9 bhashaon ke anuvaad
├── requirements.txt
├── templates/           # HTML pages
│   ├── base.html
│   ├── home.html
│   ├── donate.html
│   ├── donate_success.html
│   ├── donations.html
│   ├── needs.html
│   ├── volunteer.html
│   ├── admin_login.html
│   └── admin.html
└── static/
    ├── style.css
    ├── img/             # har cheez ki taiyaar tasveerein (kambal, sweater...)
    └── uploads/         # donor ki photo yahan save hoti hai
```

## AWS

Donor ki photo ke liye **Amazon S3** ka support code me hai (`app.py`
ka `save_photo`). Teen tareeke se chalta hai, bina code badle:

1. **Local (default)** — kuch set na karo, photo `static/uploads/`
   me save hoti hai. Demo aur local run ke liye yahi kaafi hai.
2. **AWS S3** — `S3_BUCKET` environment variable me bucket ka naam
   do (aur zaroorat ho to `AWS_REGION`, default `ap-south-1`).
   Photo bucket me jaati hai aur card par wahi URL dikhta hai.
   Iske liye `pip install boto3` chahiye.
3. **LocalStack (AWS open-source, bina AWS account)** —
   `S3_BUCKET` ke saath `S3_ENDPOINT_URL=http://localhost:4566`
   do; wahi S3 code LocalStack par chalta hai.

S3 upload kisi wajah se fail ho to photo apne aap local save ho
jaati hai, taaki donor ka form kabhi na ruke. Admin password aur
secret key bhi environment variable se aate hain, code me nahi.

---

Banaya hai **Sumit Kumar Patel** ne — B.Tech CSE (Data Science),
Oriental College of Technology, Bhopal.
Amazon Winter Hacks (17–20 Dec 2026) ke liye.
