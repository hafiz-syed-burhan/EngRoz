"""
seed_data.py
------------
Populates a fresh database with a starter set of paragraphs (Roman
Urdu + English, grouped by topic and difficulty), their hard-word
glossaries, the badge catalogue, and one demo admin account so the
app is usable immediately after `docker compose up` without any
manual data entry.

Seeding is idempotent: it checks row counts before inserting, so
running it again (e.g. on every container restart) never creates
duplicates.
"""

from sqlalchemy.orm import Session

from app.models import Badge, HardWord, Paragraph, User
from app.security import hash_password

STARTER_PARAGRAPHS = [
    {
        "topic": "daily_life",
        "difficulty": "beginner",
        "day_number": 1,
        "roman_urdu_text": (
            "Aaj subah mai jaldi utha aur nashta banaya. Mausam bohat khushgawar tha, "
            "isi liye maine thora paidal chalna bhi pasand kiya. Uske baad mai apne kaam "
            "ke liye tayar hua aur ghar se nikla."
        ),
        "english_text": (
            "Today I woke up early in the morning and made breakfast. The weather was "
            "very pleasant, so I also enjoyed a short walk. After that I got ready for "
            "my work and left the house."
        ),
        "hard_words": [
            ("khushgawar", "pleasant / suhawna mausam"),
            ("nashta", "breakfast"),
            ("tayar", "ready"),
        ],
    },
    {
        "topic": "office",
        "difficulty": "beginner",
        "day_number": 2,
        "roman_urdu_text": (
            "Office mein aaj meeting thi jisme humein naye project ke baare mein bataya "
            "gaya. Sab colleagues ne apni ray di aur hum ne mil kar ek plan tayar kiya."
        ),
        "english_text": (
            "There was a meeting at the office today where we were told about the new "
            "project. All colleagues shared their opinion and together we prepared a "
            "plan."
        ),
        "hard_words": [
            ("ray", "opinion"),
            ("colleagues", "saath kaam karne wale log"),
        ],
    },
    {
        "topic": "travel",
        "difficulty": "intermediate",
        "day_number": 3,
        "roman_urdu_text": (
            "Pichle hafte hum ne ek short trip plan ki thi. Raste mein traffic ki wajah "
            "se thori der ho gayi, lekin manzil par pohanch kar sara safar ka thakaan "
            "khatam ho gaya."
        ),
        "english_text": (
            "Last week we had planned a short trip. Due to traffic on the way we got a "
            "little delayed, but once we reached the destination, all the tiredness of "
            "the journey disappeared."
        ),
        "hard_words": [
            ("manzil", "destination"),
            ("thakaan", "tiredness"),
            ("safar", "journey"),
        ],
    },
    {
        "topic": "emotions",
        "difficulty": "intermediate",
        "day_number": 4,
        "roman_urdu_text": (
            "Jab result aaya to pehle thori pareshani hui, lekin jab maine dekha ke "
            "mehnat rang laayi hai to bohat khushi mehsoos hui aur sab tension door ho "
            "gayi."
        ),
        "english_text": (
            "When the result came, I felt a little worried at first, but when I saw "
            "that the hard work had paid off, I felt very happy and all the tension "
            "went away."
        ),
        "hard_words": [
            ("pareshani", "worry"),
            ("mehnat rang laayi", "hard work paid off"),
        ],
    },
    {
        "topic": "technology",
        "difficulty": "advanced",
        "day_number": 5,
        "roman_urdu_text": (
            "Aaj kal automation aur cloud deployment software industry ka ek buniyadi "
            "hissa ban chuke hain. Ek acha developer wahi hai jo apne code ko manually "
            "chalane ki bajaye pipeline ke zariye automatically deploy karna jaanta ho."
        ),
        "english_text": (
            "Nowadays automation and cloud deployment have become a fundamental part of "
            "the software industry. A good developer is one who knows how to deploy "
            "their code automatically through a pipeline instead of running it "
            "manually."
        ),
        "hard_words": [
            ("buniyadi", "fundamental"),
            ("zariye", "through / by means of"),
        ],
    },

    {"topic": "family", "difficulty": "beginner", "day_number": 6,
     "roman_urdu_text": "Hamare ghar mein har Jumma ko sab log ikattha hote hain. Ammi khaas khana banati hain aur hum sab milkar baithte hain. Ye waqt poori family ke liye bohat qeemti hota hai.",
     "english_text": "In our house, everyone gathers together every Friday. Mom cooks special food and we all sit together. This time is very precious for the whole family.",
     "hard_words": [("ikattha", "gathered / together"), ("qeemti", "precious")]},

    {"topic": "weather", "difficulty": "beginner", "day_number": 7,
     "roman_urdu_text": "Aaj barish shuru ho gayi aur mausam thanda ho gaya. Log chatri le kar bahar nikle. Sarkon par pani jama ho gaya tha isliye traffic dheema tha.",
     "english_text": "Today it started raining and the weather turned cold. People went outside carrying umbrellas. Water had accumulated on the roads so traffic was slow.",
     "hard_words": [("jama", "accumulated"), ("dheema", "slow")]},

    {"topic": "food", "difficulty": "beginner", "day_number": 8,
     "roman_urdu_text": "Mujhe biryani bohat pasand hai, khaas taur par jab ammi ghar par banati hain. Hum aksar Sunday ko sath baith kar khana khate hain. Khane ke baad chai zaroor peete hain.",
     "english_text": "I like biryani a lot, especially when mom makes it at home. We often sit together and eat on Sunday. We always drink tea after the meal.",
     "hard_words": [("khaas taur par", "especially"), ("zaroor", "definitely")]},

    {"topic": "shopping", "difficulty": "beginner", "day_number": 9,
     "roman_urdu_text": "Kal mai bazar gaya nayi shirt khareedne. Dukaandaar ne accha discount diya. Mujhe wo shirt bohat pasand aayi isliye maine do le lin.",
     "english_text": "Yesterday I went to the market to buy a new shirt. The shopkeeper gave a good discount. I liked that shirt a lot so I bought two.",
     "hard_words": [("dukaandaar", "shopkeeper")]},

    {"topic": "friendship", "difficulty": "beginner", "day_number": 10,
     "roman_urdu_text": "Mera sabse acha dost bachpan se mere sath hai. Hum har mushkil waqt mein ek dosre ka sath dete hain. Uski company mein waqt kaise guzarta hai pata hi nahi chalta.",
     "english_text": "My best friend has been with me since childhood. We support each other in every difficult time. In his company, I don't even realize how time passes.",
     "hard_words": [("mushkil", "difficult"), ("guzarta", "passes")]},

    {"topic": "hobbies", "difficulty": "beginner", "day_number": 11,
     "roman_urdu_text": "Weekend par mujhe painting karna bohat pasand hai. Ye mujhe relax karne mein madad karta hai. Kabhi kabhi mai ghanton tak paint karta rehta hoon.",
     "english_text": "On weekends I really enjoy painting. It helps me relax. Sometimes I keep painting for hours.",
     "hard_words": [("madad", "help"), ("ghanton", "for hours")]},

    {"topic": "transportation", "difficulty": "beginner", "day_number": 12,
     "roman_urdu_text": "Office jaane ke liye mai roz bus leta hoon. Kabhi kabhi rush ki wajah se bohat late ho jata hai. Isliye ab mai thora jaldi ghar se nikalta hoon.",
     "english_text": "I take the bus every day to go to the office. Sometimes because of the rush I get very late. That's why now I leave home a little early.",
     "hard_words": [("wajah", "reason")]},

    {"topic": "neighbors", "difficulty": "beginner", "day_number": 13,
     "roman_urdu_text": "Hamare paros mein ek bohat achi family rehti hai. Wo hamesha musibat mein madad karte hain. Eid par hum ek dosre ke ghar zaroor jate hain.",
     "english_text": "A very good family lives next door to us. They always help in times of trouble. On Eid we definitely visit each other's homes.",
     "hard_words": [("paros", "neighborhood"), ("musibat", "trouble")]},

    {"topic": "weekend", "difficulty": "beginner", "day_number": 14,
     "roman_urdu_text": "Weekend par mai apne parivar ke sath waqt guzarta hoon. Hum kabhi park jate hain to kabhi ghar par hi movie dekhte hain. Ye din poore hafte ka sabse acha din hota hai.",
     "english_text": "On weekends I spend time with my family. Sometimes we go to the park, or sometimes we just watch a movie at home. This day is the best day of the whole week.",
     "hard_words": [("parivar", "family")]},

    {"topic": "daily_life", "difficulty": "beginner", "day_number": 15,
     "roman_urdu_text": "Mai roz subah 6 baje uthta hoon. Pehle namaz parhta hoon, phir exercise karta hoon. Iske baad nashta karke office ke liye tayar hota hoon.",
     "english_text": "I wake up every morning at 6 o'clock. First I pray, then I exercise. After that I have breakfast and get ready for the office.",
     "hard_words": [("tayar", "ready")]},

    {"topic": "pets", "difficulty": "beginner", "day_number": 16,
     "roman_urdu_text": "Hamare ghar mein ek pyara sa kutta hai jiska naam Rocky hai. Wo hamesha darwaze par khara hoke hamara intezar karta hai. Sab family members usse bohat pyar karte hain.",
     "english_text": "We have a lovely dog at home named Rocky. He always stands at the door waiting for us. All family members love him a lot.",
     "hard_words": [("intezar", "waiting")]},

    {"topic": "hobbies", "difficulty": "beginner", "day_number": 17,
     "roman_urdu_text": "Mujhe novels padhna bohat pasand hai. Har mahine mai kam se kam ek kitaab zaroor padhta hoon. Kitabein hamein naye ideas aur nayi soch dete hain.",
     "english_text": "I really like reading novels. I make sure to read at least one book every month. Books give us new ideas and new perspectives.",
     "hard_words": [("kam se kam", "at least"), ("soch", "thinking / perspective")]},

    {"topic": "office", "difficulty": "intermediate", "day_number": 18,
     "roman_urdu_text": "Aaj office mein deadline ki wajah se sab bohat pareshan the. Manager ne sab se extra hours kaam karne ko kaha. Team ne mil kar project waqt par complete kar liya.",
     "english_text": "Today everyone at the office was very stressed because of the deadline. The manager asked everyone to work extra hours. The team worked together and completed the project on time.",
     "hard_words": [("pareshan", "stressed")]},

    {"topic": "technology", "difficulty": "intermediate", "day_number": 19,
     "roman_urdu_text": "Naya smartphone lene se pehle mai hamesha reviews padhta hoon. Iss dafa maine ek aisa phone khareeda jiska camera bohat acha hai. Battery bhi poora din chal jati hai.",
     "english_text": "Before buying a new smartphone I always read reviews. This time I bought a phone whose camera is very good. The battery also lasts the whole day.",
     "hard_words": [("dafa", "time / instance")]},

    {"topic": "health", "difficulty": "intermediate", "day_number": 20,
     "roman_urdu_text": "Doctor ne mujhe roz walk karne ki advice di hai. Pehle mujhe lagta tha ye mushkil hoga lekin ab mujhe iski aadat ho gayi hai. Sehat mein kaafi behtri aa gayi hai.",
     "english_text": "The doctor advised me to walk daily. At first I thought it would be difficult, but now I have become used to it. There has been considerable improvement in my health.",
     "hard_words": [("aadat", "habit"), ("behtri", "improvement")]},

    {"topic": "festivals", "difficulty": "intermediate", "day_number": 21,
     "roman_urdu_text": "Eid ka din poore saal ka sabse khushi wala din hota hai. Ghar mein nayi kapre pehne jate hain aur mehmano ka ana laga rehta hai. Bachpan ki Eid ki yaadein aaj bhi taaza hain.",
     "english_text": "Eid is the happiest day of the whole year. New clothes are worn at home and guests keep coming. Memories of childhood Eid are still fresh today.",
     "hard_words": [("mehmano", "guests"), ("taaza", "fresh")]},

    {"topic": "sports", "difficulty": "intermediate", "day_number": 22,
     "roman_urdu_text": "Pakistan aur India ka cricket match hamesha bohat exciting hota hai. Log ghanton pehle se TV ke saamne baith jate hain. Stadium ka mahaul dekhne layak hota hai.",
     "english_text": "The cricket match between Pakistan and India is always very exciting. People sit in front of the TV hours in advance. The atmosphere of the stadium is worth seeing.",
     "hard_words": [("mahaul", "atmosphere"), ("layak", "worth")]},

    {"topic": "education", "difficulty": "intermediate", "day_number": 23,
     "roman_urdu_text": "University ki zindagi high school se bilkul different hoti hai. Yahan aap khud apni responsibility uthate hain. Naye dost banana aur independent hona iska sabse acha hissa hai.",
     "english_text": "University life is completely different from high school. Here you take your own responsibility. Making new friends and becoming independent is the best part of it.",
     "hard_words": [("hissa", "part")]},

    {"topic": "job_interview", "difficulty": "intermediate", "day_number": 24,
     "roman_urdu_text": "Kal mera ek company mein interview tha jiske liye maine kaafi preparation ki thi. Interviewer ne mushkil sawalat puche lekin mai confidently jawab de saka. Ummeed hai result acha aayega.",
     "english_text": "Yesterday I had an interview at a company for which I had prepared a lot. The interviewer asked difficult questions but I was able to answer confidently. I hope the result will be good.",
     "hard_words": [("sawalat", "questions"), ("ummeed", "hope")]},

    {"topic": "traffic", "difficulty": "intermediate", "day_number": 25,
     "roman_urdu_text": "Karachi ka traffic din ba din zyada hota ja raha hai. Office aane jaane mein kaafi waqt zaya ho jata hai. Kuch log ab bike use karna zyada pasand karte hain traffic se bachne ke liye.",
     "english_text": "Karachi's traffic is increasing day by day. A lot of time gets wasted commuting to and from the office. Some people now prefer using a bike more to avoid traffic.",
     "hard_words": [("zaya", "wasted"), ("bachne", "to avoid")]},

    {"topic": "electricity", "difficulty": "intermediate", "day_number": 26,
     "roman_urdu_text": "Garmi ke mausam mein bijli ki loadshedding bohat pareshan karti hai. Log UPS aur generator use karte hain is problem se nimatne ke liye. Bijli ka bill bhi is mausam mein zyada aata hai.",
     "english_text": "In the summer season, power loadshedding is very troublesome. People use UPS and generators to deal with this problem. The electricity bill also comes higher in this season.",
     "hard_words": [("nimatne", "to deal with")]},

    {"topic": "internet", "difficulty": "intermediate", "day_number": 27,
     "roman_urdu_text": "Aaj kal internet ke bagair zindagi tasawwur karna mushkil hai. Kaam, taleem, aur entertainment sab kuch internet par depend karta hai. Lekin iska zyada istemal sehat ke liye nuksaan deh bhi ho sakta hai.",
     "english_text": "Nowadays it's hard to imagine life without the internet. Work, education, and entertainment all depend on the internet. But excessive use of it can also be harmful for health.",
     "hard_words": [("tasawwur", "imagine"), ("nuksaan deh", "harmful")]},

    {"topic": "gym", "difficulty": "intermediate", "day_number": 28,
     "roman_urdu_text": "Maine teen mahine pehle gym join kiya tha. Shuru mein bohat mushkil laga lekin ab mujhe workout karne mein maza aata hai. Sehat ke sath sath confidence bhi barh gaya hai.",
     "english_text": "I joined the gym three months ago. In the beginning it felt very difficult but now I enjoy working out. Along with health, my confidence has also increased.",
     "hard_words": [("maza", "enjoyment")]},

    {"topic": "movies", "difficulty": "intermediate", "day_number": 29,
     "roman_urdu_text": "Weekend par hum aksar cinema jate hain nayi movie dekhne. Popcorn ke sath movie dekhne ka apna hi maza hai. Kal maine ek bohat acha action film dekhi jisme kahani bhi kaafi interesting thi.",
     "english_text": "On weekends we often go to the cinema to watch a new movie. There is a special joy in watching a movie with popcorn. Yesterday I watched a very good action film in which the story was also quite interesting.",
     "hard_words": [("kahani", "story")]},

    {"topic": "market", "difficulty": "intermediate", "day_number": 30,
     "roman_urdu_text": "Eid se pehle bazar mein bohat rush hoti hai. Log kapre, jootey aur mithaiyan khareedte hain. Dukaandaar bhi is mausam mein achi khaasi kamai kar lete hain.",
     "english_text": "There is a lot of rush in the market before Eid. People buy clothes, shoes, and sweets. Shopkeepers also earn quite well during this season.",
     "hard_words": [("kamai", "earning"), ("mithaiyan", "sweets")]},

    {"topic": "environment", "difficulty": "intermediate", "day_number": 31,
     "roman_urdu_text": "Shehron mein pollution ka masla din ba din barh raha hai. Gari aur factory ka dhuwan hawa ko ganda kar raha hai. Hamein darakhton lagane aur environment bachane ki zaroorat hai.",
     "english_text": "The problem of pollution in cities is increasing day by day. Smoke from cars and factories is polluting the air. We need to plant trees and save the environment.",
     "hard_words": [("dhuwan", "smoke"), ("darakhton", "trees")]},

    {"topic": "social_media", "difficulty": "intermediate", "day_number": 32,
     "roman_urdu_text": "Social media ne logon ke ek dusre se judne ka tareeqa badal diya hai. Hum door baithe dosto se bhi pal pal ki khabar rakh sakte hain. Lekin iska zyada istemal waqt zaya karne ka sabab bhi banta hai.",
     "english_text": "Social media has changed the way people connect with each other. We can stay updated moment to moment even with friends sitting far away. But its excessive use also becomes a cause of wasting time.",
     "hard_words": [("judne", "to connect"), ("sabab", "cause")]},

    {"topic": "finance", "difficulty": "intermediate", "day_number": 33,
     "roman_urdu_text": "Mahine ke shuru mein hi budget banana bohat zaroori hota hai. Isse pata chalta hai ke paise kahan kharch ho rahe hain. Bachat karna future ke liye bohat ahem hai.",
     "english_text": "It's very important to make a budget right at the start of the month. It tells you where the money is being spent. Saving is very important for the future.",
     "hard_words": [("bachat", "saving"), ("ahem", "important")]},

    {"topic": "marriage", "difficulty": "intermediate", "day_number": 34,
     "roman_urdu_text": "Meri cousin ki shaadi agle mahine hai aur poori family bohat excited hai. Ghar mein taiyariyan zoron se chal rahi hain. Sab rishtedar dur dur se aane wale hain.",
     "english_text": "My cousin's wedding is next month and the whole family is very excited. Preparations at home are in full swing. All relatives are coming from far away.",
     "hard_words": [("taiyariyan", "preparations"), ("rishtedar", "relatives")]},

    {"topic": "technology", "difficulty": "advanced", "day_number": 35,
     "roman_urdu_text": "Artificial intelligence ne bohat se industries ko bunyadi tor par tabdeel kar diya hai. Companies ab automation ke zariye apni efficiency barha rahi hain. Lekin iske sath rozgar khatam hone ka khadsha bhi paida hua hai.",
     "english_text": "Artificial intelligence has fundamentally transformed many industries. Companies are now increasing their efficiency through automation. But along with this, a concern about job losses has also arisen.",
     "hard_words": [("tabdeel", "transformed"), ("khadsha", "concern")]},

    {"topic": "environment", "difficulty": "advanced", "day_number": 36,
     "roman_urdu_text": "Climate change ek aisa masla hai jiska asar poori dunya par parr raha hai. Barhta hua temperature glaciers ko pighla raha hai jisse samandar ki satah barh rahi hai. Hukumaton ko is masle par foran iqdamaat uthane chahiye.",
     "english_text": "Climate change is a problem whose effect is falling on the whole world. Rising temperatures are melting glaciers, which is raising sea levels. Governments should take immediate measures on this issue.",
     "hard_words": [("satah", "level"), ("iqdamaat", "measures")]},

    {"topic": "education", "difficulty": "advanced", "day_number": 37,
     "roman_urdu_text": "Taleemi nizaam mein tabdeeli waqt ki ahem zaroorat ban chuki hai. Sirf ratta lagane ki bajaye tulba ko tanqeedi soch sikhani chahiye. Practical knowledge ko nisaab ka hissa banana zaroori hai.",
     "english_text": "Change in the education system has become an important need of the time. Instead of just rote learning, students should be taught critical thinking. It is necessary to make practical knowledge part of the curriculum.",
     "hard_words": [("tulba", "students"), ("tanqeedi soch", "critical thinking")]},

    {"topic": "health", "difficulty": "advanced", "day_number": 38,
     "roman_urdu_text": "Mental health ko physical health jitni hi ahmiyat dena chahiye lekin hamare mashray mein iske baare mein kaafi khamoshi payi jati hai. Stress aur anxiety ko nazar andaz karna aage chal kar bare masail ka sabab ban sakta hai. Logon ko iske baare mein baat karne mein jhijak mehsoos nahi honi chahiye.",
     "english_text": "Mental health should be given as much importance as physical health, but there is quite a lot of silence about it in our society. Ignoring stress and anxiety can become the cause of bigger problems later on. People should not feel hesitant to talk about it.",
     "hard_words": [("ahmiyat", "importance"), ("jhijak", "hesitation")]},

    {"topic": "finance", "difficulty": "advanced", "day_number": 39,
     "roman_urdu_text": "Inflation ki wajah se aam admi ke liye zindagi guzarna mushkil hota ja raha hai. Bunyadi zaroorat ki cheezon ki qeematon mein musalsal izafa ho raha hai. Maahireen ka kehna hai ke economic policy mein bunyadi taghayyur ki zaroorat hai.",
     "english_text": "Due to inflation, life is becoming difficult for the common man. There is a continuous increase in the prices of basic necessities. Experts say that fundamental change is needed in economic policy.",
     "hard_words": [("izafa", "increase"), ("maahireen", "experts")]},

    {"topic": "technology", "difficulty": "advanced", "day_number": 40,
     "roman_urdu_text": "Cybersecurity aaj kal har company ke liye ek buniyadi zaroorat ban chuki hai. Hackers hamesha naye tareeqon se system mein ghusne ki koshish karte hain. Isliye organizations ko apne data ko mehfooz rakhne ke liye musalsal invest karna parta hai.",
     "english_text": "Cybersecurity has become a fundamental necessity for every company these days. Hackers always try new ways to break into systems. That's why organizations have to continuously invest in keeping their data secure.",
     "hard_words": [("mehfooz", "secure"), ("musalsal", "continuous")]},

    {"topic": "freelancing", "difficulty": "advanced", "day_number": 41,
     "roman_urdu_text": "Freelancing ne logon ko traditional job ke bina bhi paisa kamane ka moka diya hai. Lekin is field mein consistency aur self-discipline bohat zaroori hai. Shuru mein clients dhoondna mushkil hota hai lekin waqt ke sath reputation banti jati hai.",
     "english_text": "Freelancing has given people the opportunity to earn money even without a traditional job. But consistency and self-discipline are very important in this field. Finding clients in the beginning is difficult, but reputation builds over time.",
     "hard_words": [("moka", "opportunity")]},

    {"topic": "village_life", "difficulty": "advanced", "day_number": 42,
     "roman_urdu_text": "Gaon ki zindagi shehar ke muqable mein kaafi sukoon wali hoti hai lekin sahulaton ki kami bhi mehsoos hoti hai. Log aik dusre se qareeb hote hain aur mushkil waqt mein sath dete hain. Kheti bari yahan ki maashiyat ka bara hissa hai.",
     "english_text": "Village life is quite peaceful compared to the city, but the lack of facilities is also felt. People are close to each other and support each other in difficult times. Farming is a big part of the local economy here.",
     "hard_words": [("sukoon", "peace"), ("maashiyat", "economy")]},

    {"topic": "festivals", "difficulty": "advanced", "day_number": 43,
     "roman_urdu_text": "Ramadan ka mahina sirf bhookay rehne ka naam nahi balke sabr aur khud par qaboo paane ki tarbiyat deta hai. Iftar ke waqt poora ghar ikattha hota hai aur ye lamha bohat khaas hota hai. Ye mahina hamein garibon ka khayal rakhna bhi sikhata hai.",
     "english_text": "The month of Ramadan is not just about staying hungry but teaches patience and self-control. At iftar time the whole house gathers together and this moment is very special. This month also teaches us to take care of the poor.",
     "hard_words": [("sabr", "patience"), ("tarbiyat", "training")]},

    {"topic": "office", "difficulty": "advanced", "day_number": 44,
     "roman_urdu_text": "Night shift mein kaam karna body ke natural cycle ke khilaaf hota hai isliye ye sehat par asar dalta hai. Neend ki kami se concentration aur mood dono mutasir hote hain. Companies ko apne employees ki sehat ka khayal rakhte huay policies banani chahiye.",
     "english_text": "Working night shifts goes against the body's natural cycle, so it affects health. Lack of sleep affects both concentration and mood. Companies should make policies keeping their employees' health in mind.",
     "hard_words": [("mutasir", "affected"), ("khilaaf", "against")]},

    {"topic": "city_life", "difficulty": "advanced", "day_number": 45,
     "roman_urdu_text": "Bari shehron mein zindagi tez raftar se chalti hai jahan har koi apni manzil ki taraf bhagta nazar aata hai. Ye raftar taraqqi to laati hai lekin sath hi stress aur tanhai ka ehsaas bhi barhati hai. Balance qaim rakhna aaj ke daur ka sabse bara challenge hai.",
     "english_text": "Life in big cities moves at a fast pace where everyone appears to be running toward their destination. This pace does bring progress, but it also increases the feeling of stress and loneliness. Maintaining balance is the biggest challenge of today's era.",
     "hard_words": [("raftar", "pace"), ("tanhai", "loneliness")]},

    {"topic": "food", "difficulty": "advanced", "day_number": 46,
     "roman_urdu_text": "Cooking sirf pait bharne ka zariya nahi balke ek fun bhi hai jisme sabr aur mehnat dono chahiye hoti hai. Har dish ke apne specific ingredients aur technique hote hain jo waqt ke sath seekhe jate hain. Ghar ka khana hamesha bahar ke khane se zyada sehat mand hota hai.",
     "english_text": "Cooking is not just a means of filling the stomach but also an art that requires both patience and effort. Every dish has its own specific ingredients and technique that are learned over time. Home food is always healthier than food from outside.",
     "hard_words": [("zariya", "means"), ("sehat mand", "healthy")]},

    {"topic": "technology", "difficulty": "advanced", "day_number": 47,
     "roman_urdu_text": "Mera laptop pichle hafte achanak kharab ho gaya tha aur mujhe office ka kaam rukta hua mehsoos hua. Technician ne bataya ke hardware ka masla tha jo repair hone mein kaafi din lag gaye. Ab mai backup rakhna nahi bhoolta taake aisi situation dobara na ho.",
     "english_text": "My laptop suddenly broke down last week and I felt my office work was getting stuck. The technician said there was a hardware problem which took several days to repair. Now I don't forget to keep a backup so that such a situation doesn't happen again.",
     "hard_words": [("achanak", "suddenly")]},

    {"topic": "education", "difficulty": "advanced", "day_number": 48,
     "roman_urdu_text": "Final exams ke qareeb aate hi tulba par pressure barh jata hai aur neendein kum ho jati hain. Time management is waqt sabse zyada kaam ki cheez sabit hoti hai. Jo log poore semester consistent rehte hain unhe akhri waqt itni pareshani nahi hoti.",
     "english_text": "As final exams approach, pressure increases on students and sleep decreases. Time management proves to be the most useful thing at this time. Those who stay consistent throughout the semester don't face as much trouble at the last moment.",
     "hard_words": [("sabit", "proves")]},

    {"topic": "hobbies", "difficulty": "advanced", "day_number": 49,
     "roman_urdu_text": "Ghar mein chota sa garden banana na sirf ghar ki khoobsurati barhata hai balke mental peace bhi deta hai. Paudon ki dekhbhal karna sabr aur zimmedari sikhata hai. Subah subah paudon ko pani dena mere din ka sabse pursukoon hissa hota hai.",
     "english_text": "Creating a small garden at home not only increases the beauty of the house but also gives mental peace. Taking care of plants teaches patience and responsibility. Watering the plants early in the morning is the most peaceful part of my day.",
     "hard_words": [("khoobsurati", "beauty"), ("pursukoon", "peaceful")]},

    {"topic": "technology", "difficulty": "advanced", "day_number": 50,
     "roman_urdu_text": "DevOps ka maqsad development aur operations teams ke darmiyan faasla khatam karna hai taake software zyada tezi se aur reliably deliver ho sake. Continuous integration aur continuous deployment is process ka bunyadi hissa hain. Jo companies is culture ko apnati hain wo apne competitors se aage nikal jati hain.",
     "english_text": "The purpose of DevOps is to eliminate the gap between development and operations teams so that software can be delivered faster and more reliably. Continuous integration and continuous deployment are a fundamental part of this process. Companies that adopt this culture get ahead of their competitors.",
     "hard_words": [("faasla", "gap"), ("apnati", "adopt")]},
]

BADGE_CATALOGUE = [
    dict(code="first_step", title="First Step", description="Complete your very first paragraph.",
         icon="🌱", threshold=1, metric="paragraphs_done"),
    dict(code="week_streak", title="One Week Strong", description="Keep a 7 day practice streak.",
         icon="🔥", threshold=7, metric="streak_days"),
    dict(code="month_streak", title="Unstoppable", description="Keep a 30 day practice streak.",
         icon="🏆", threshold=30, metric="streak_days"),
    dict(code="word_collector", title="Word Collector", description="Learn 50 hard words total.",
         icon="📚", threshold=50, metric="words_learned"),
    dict(code="ten_paragraphs", title="Consistent Reader", description="Finish 10 paragraphs.",
         icon="📖", threshold=10, metric="paragraphs_done"),
]


def seed_all(db: Session) -> None:
    existing_days = {p.day_number for p in db.query(Paragraph.day_number).all()}
    if True:
        for item in STARTER_PARAGRAPHS:
            if item["day_number"] in existing_days:
                continue
            paragraph = Paragraph(
                topic=item["topic"],
                difficulty=item["difficulty"],
                day_number=item["day_number"],
                roman_urdu_text=item["roman_urdu_text"],
                english_text=item["english_text"],
            )
            db.add(paragraph)
            db.flush()  # assigns paragraph.id before we attach hard words
            for word, meaning in item["hard_words"]:
                db.add(HardWord(paragraph_id=paragraph.id, word=word, roman_urdu_meaning=meaning))
        db.commit()

    if db.query(Badge).count() == 0:
        for badge in BADGE_CATALOGUE:
            db.add(Badge(**badge))
        db.commit()

    if db.query(User).filter(User.email == "admin@engroz.local").first() is None:
        admin = User(
            full_name="EngRoz Admin",
            email="admin@engroz.local",
            hashed_password=hash_password("ChangeMe123"),
            is_admin=True,
        )
        db.add(admin)
        db.commit()
