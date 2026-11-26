"""
Nagpur Rural Multilingual Complaint Dataset Generator
Generates a realistic, balanced, multi-sector, tri-lingual (English, Marathi, Hindi)
citizen complaint dataset tailored to rural villages of Nagpur District.
Categories: Water, Roads, Education, Healthcare, Sanitation, Electricity
"""

import os
import json
import pandas as pd
from typing import List, Dict

# Authentic complaints across 6 sectors in English, Marathi (Devanagari), and Hindi (Devanagari)
COMPLAINT_TEMPLATES = {
    "Water": {
        "en": [
            ("Main drinking water borewell has broken down and women must walk 2 km daily.", "High"),
            ("Tap water supplied through Gram Panchayat pipeline is muddy and smells like sewage.", "High"),
            ("Water pipeline burst near the village temple, causing water wastage and flooding.", "Medium"),
            ("Overhead drinking water tank has not been cleaned or chlorinated for over six months.", "Medium"),
            ("Community well dried up completely; immediate water tanker supply is urgently needed.", "High"),
            ("Handpump cylinder is broken in Ward 3 and no water is coming out.", "Medium"),
            ("Drinking water is only supplied for 15 minutes every three days in Dalit basti.", "High"),
            ("Fluoride and salinity in borewell water causing joint pain among villagers.", "High"),
            ("Submersible motor at the community reservoir got burnt due to power fluctuations.", "High"),
            ("Public water standpost valve is leaking heavily and needs replacement.", "Low"),
            ("Water filter plant installed under Jal Jeevan Mission is non-functional.", "Medium"),
            ("Cattle drinking trough has no water connection, farmers facing severe crisis.", "Low"),
            ("Pipeline connection requested six months ago for new layout is still pending.", "Low"),
            ("Contaminated pond water is mixing with village drinking supply after heavy rain.", "High"),
            ("Borewell depth is insufficient, drying up before peak summer months.", "Medium"),
            ("Public handpump handle is cracked and poses risk of injury to children.", "Low"),
            ("Chlorine tablets not provided by health department for household purification.", "Low"),
            ("Water billing dispute between panchayat and MJP has cut off bulk water supply.", "High"),
            ("Drain water leaking into the underground drinking water storage sump.", "High"),
            ("Jal Jeevan Mission contractor left pipeline digging open, no water connection provided.", "Medium")
        ],
        "mr": [
            ("गावातील मुख्य हातपंप गेल्या आठवड्यापासून बंद पडला असून पिण्याच्या पाण्याचे हाल होत आहेत.", "High"),
            ("ग्रामपंचायतीच्या नळाला अत्यंत गढूळ आणि दुर्गंधीयुक्त पाणी येत असून आजार पसरत आहेत.", "High"),
            ("मंदिरासमोरील मुख्य पिण्याच्या पाण्याची पाईपलाईन फुटल्याने लाखो लिटर पाणी वाया जात आहे.", "Medium"),
            ("गावातील पाण्याच्या टाकीची स्वच्छता गेल्या सहा महिन्यांपासून झालेली नाही, गाळ साचला आहे.", "Medium"),
            ("उन्हाळ्यामुळे सार्वजनिक विहीर कोरडी पडली असून तातडीने पिण्याच्या पाण्याचा टँकर सुरू करा.", "High"),
            ("वार्ड क्रमांक २ मधील हातपंपाचे हँडल तुटल्याने महिलांना शेतातून पाणी आणावे लागत आहे.", "Medium"),
            ("दलित वस्तीमध्ये आठवड्यातून एकदाच फक्त अर्धा तास पाणी सोडले जात आहे, हा अन्याय दूर करा.", "High"),
            ("बोअरवेलच्या पाण्यामध्ये पांढरा थर आणि क्षाराचे प्रमाण जास्त असल्याने पोटाचे विकार वाढले आहेत.", "High"),
            ("जलकुंभाची सबमर्सिबल मोटार जळाली असून नवीन मोटार बसवण्याची मागणी आहे.", "High"),
            ("सार्वजनिक नळाची तोटी तुटल्याने पाणी रस्त्यावर वाहत आहे, नवीन तोटी बसवावी.", "Low"),
            ("जलजीवन मिशन अंतर्गत बसवलेले फिल्टर प्लांट उद्घाटनापासून बंद अवस्थेत पडून आहे.", "Medium"),
            ("गुरांच्या पिण्याच्या पाण्याच्या हौदात पाणी सोडले जात नाही, शेतकऱ्यांची अडचण होत आहे.", "Low"),
            ("नवीन वस्तीतील नळजोडणीसाठी अर्ज करून सहा महिने झाले तरी पाईपलाईन टाकली नाही.", "Low"),
            ("पावसाचे सांडपाणी पिण्याच्या पाण्याच्या विहिरीत मिसळत असल्याने आरोग्याला गंभीर धोका आहे.", "High"),
            ("गावातील बोअरवेलची खोली कमी असल्याने मार्च महिन्यातच पाणी आटले आहे, नवीन बोअरवेल द्या.", "Medium"),
            ("हातपंपाचे हँडल सैल झाले असून लहान मुलांना पाणी भरताना इजा होण्याची भीती आहे.", "Low"),
            ("आरोग्य विभागाकडून विहिरीत टाकण्यासाठी टीसीएल (ब्लिचिंग पावडर) उपलब्ध करून दिलेली नाही.", "Low"),
            ("वीज बिल न भरल्याने महावितरणने नळ योजनेचा वीजपुरवठा खंडित केला आहे, गाव तहानलेला आहे.", "High"),
            ("उघड्या गटाराचे पाणी पिण्याच्या पाण्याच्या पाईपलाईनच्या गळतीतून आत ओढले जात आहे.", "High"),
            ("जलजीवन योजनेचे खड्डे रस्त्यात तसेच उघडे सोडले असून काम अपूर्ण ठेवले आहे.", "Medium")
        ],
        "hi": [
            ("गांव के मुख्य बोरवेल का पंप खराब हो गया है और लोगों को पीने के पानी के लिए दूर जाना पड़ रहा है।", "High"),
            ("नल से बदबूदार और पीला गंदा पानी आ रहा है जिससे गांव में उल्टी-दस्त की शिकायत बढ़ रही है।", "High"),
            ("मेन रोड पर पानी की पाइपलाइन फूट गई है और सड़क पर जलभराव हो गया है।", "Medium"),
            ("गांव की पानी की बड़ी टंकी की सफाई पिछले कई महीनों से नहीं हुई है, अंदर काई जम गई है।", "Medium"),
            ("गर्मी शुरू होते ही गांव का कुआं सूख गया है, तत्काल पानी का टैंकर भिजवाया जाए।", "High"),
            ("वार्ड नंबर ४ का हैंडपंप पिछले एक पखवाड़े से बंद पड़ा है, मरम्मत की सख्त जरूरत है।", "Medium"),
            ("बस्ती में केवल हफ्ते में दो बार ही पानी की सप्लाई होती है, पर्याप्त पानी नहीं मिलता।", "High"),
            ("हैंडपंप का पानी बहुत खारा है जिससे ग्रामीणों को पथरी और जोड़ों की समस्या हो रही है।", "High"),
            ("जलमीनार की मोटर जल गई है और पूरा गांव पिछले तीन दिनों से प्यासा बैठा है।", "High"),
            ("सार्वजनिक नल का वाल्व खराब है और लगातार पानी बहकर बर्बाद हो रहा है।", "Low"),
            ("हर घर जल योजना के तहत बना वाटर प्यूरीफायर प्लांट पिछले छह माह से बंद है।", "Medium"),
            ("पशुओं के पानी पीने की नाद में पानी नहीं भरा जा रहा है, चरवाहे परेशान हैं।", "Low"),
            ("नल कनेक्शन के लिए शुल्क जमा करने के बाद भी अभी तक पाइपलाइन नहीं जोड़ी गई।", "Low"),
            ("बारिश का गंदा पानी रिसकर पीने के पानी के स्रोत में जा रहा है, महामारी का खतरा है।", "High"),
            ("गांव में भूजल स्तर गिर गया है, पुराने हैंडपंप हवा फेंक रहे हैं, नया बोर कराया जाए।", "Medium"),
            ("हैंडपंप का स्टैंड उखड़ गया है, बच्चे पानी भरते समय गिर सकते हैं।", "Low"),
            ("ग्राम पंचायत में क्लोरीन की गोलियां नहीं बांटी जा रही हैं, पानी शुद्ध करने का साधन नहीं।", "Low"),
            ("बिजली कटने के कारण वाटर वर्क्स की मोटर नहीं चल पा रही और जल आपूर्ति ठप है।", "High"),
            ("नाली के पास से गुजर रही पानी की पाइपलाइन में लीकेज होने से दूषित पानी आ रहा है।", "High"),
            ("पाइपलाइन डालने के बाद ठेकेदार ने सड़क की खुदाई वैसे ही छोड़ दी, पानी भी चालू नहीं किया।", "Medium")
        ]
    },
    "Roads": {
        "en": [
            ("Approach road connecting village to national highway has massive dangerous potholes.", "High"),
            ("Small bridge culvert washed away during recent flash flood, cutting off village completely.", "High"),
            ("Gravel road connecting farm land is completely muddy and bullock carts cannot pass.", "Medium"),
            ("State transport bus service stopped entering village because of craters on access road.", "High"),
            ("Concrete road inside village cracked and sinking near the primary school gate.", "Medium"),
            ("Street between Ward 1 and 2 has no asphalt, dust causing respiratory issues in dry weather.", "Low"),
            ("Rainwater waterlogging on main village square makes it impossible for pedestrians to walk.", "Medium"),
            ("Overloaded sugarcane trucks completely destroyed newly laid tar road within two months.", "Medium"),
            ("Speed breakers urgently needed near school crossing where vehicles speed dangerously.", "Medium"),
            ("Lack of guard rails along canal road posing serious risk of vehicles falling into deep canal.", "High"),
            ("Broken slab over drainage culvert left open without warning signs on the highway junction.", "High"),
            ("Connecting road between two adjacent villages is unpaved and full of sharp loose stones.", "Low"),
            ("Street signage and reflective road studs missing along sharp hilly turns near village.", "Low"),
            ("Landslide debris partially blocking the ghat approach road to the tribal hamlet.", "High"),
            ("Contractor abandoned asphalt road work halfway, leaving sharp stones exposed for tyres.", "Medium"),
            ("Tree fallen across village bypass road blocking ambulance movement.", "High"),
            ("Lack of footpath forcing school children to walk on highway shoulder alongside speeding traffic.", "Medium"),
            ("Narrow causeway overflows every time it rains more than two inches.", "High"),
            ("Road widening project demolished drainage line without rebuilding storm drains.", "Medium"),
            ("No street paving in newly settled extension colony of daily wage agricultural workers.", "Low")
        ],
        "mr": [
            ("गावाला जोडणारा मुख्य डांबरी रस्ता पूर्ण उखडला असून जागोजागी मोठे खड्डे पडले आहेत.", "High"),
            ("पावसात नाल्यावरील जुना सिमेंटचा पूल खचल्याने गावाचा इतर गावांशी संपर्क पूर्णपणे तुटला आहे.", "High"),
            ("शेतरस्त्यावर प्रचंड चिखल झाल्याने शेतकऱ्यांना ट्रॅक्टर व बैलगाडी नेणे अशक्य झाले आहे.", "Medium"),
            ("रस्त्याची अत्यंत दुरवस्था झाल्यामुळे एसटी महामंडळाने गावात बस पाठवणे बंद केले आहे.", "High"),
            ("गावातील अंतर्गत सिमेंट काँक्रीट रस्त्याला मोठ्या भेगा पडल्या असून रस्ता खचत आहे.", "Medium"),
            ("आठवडी बाजार भरणाऱ्या रस्त्यावर डांबरीकरण नसल्याने प्रचंड धूळ उडत असून त्रास होत आहे.", "Low"),
            ("ग्रामपंचायत कार्यालयासमोर पावसाचे पाणी साचून तळे तयार होते, पायी चालणेही अशक्य आहे.", "Medium"),
            ("वाळूच्या आणि उसाच्या ओव्हरलोड डंपरमुळे नुकताच तयार झालेला रस्ता दोन महिन्यात उखडला.", "Medium"),
            ("जिल्हा परिषद शाळेसमोर वेगमर्यादा फलक आणि गतिरोधक (स्पीड ब्रेकर) तातडीने बसवण्यात यावेत.", "Medium"),
            ("कॅनॉल शेजारच्या रस्त्याला संरक्षक कठडा नसल्याने वाहने कालव्यात कोसळण्याचा मोठा धोका आहे.", "High"),
            ("मुख्य चौकातील नाल्यावरील स्लॅब तुटला असून कोणताही फलक न लावल्याने अपघात होत आहेत.", "High"),
            ("शेजारच्या गावाला जोडणारा पांदण रस्ता कच्चा असून खडी बाहेर आल्याने पंक्चर होतात.", "Low"),
            ("वळण रस्त्यावर दिशादर्शक फलक व रिफ्लेक्टर नसल्याने रात्रीच्या वेळी वाहनचालकांचा गोंधळ होतो.", "Low"),
            ("डोंगर पायथ्याशी दरड कोसळल्याने पाड्याकडे जाणारा रस्ता बंद झाला असून दगड हटवावेत.", "High"),
            ("रस्त्याचे खडीकरण करून ठेकेदार काम सोडून पळून गेला असून बारीक खडीमुळे दुचाकी घसरत आहेत.", "Medium"),
            ("वादळामुळे महामार्गावर मोठे झाड उन्मळून पडल्याने वाहतूक आणि रुग्णवाहिका अडकून पडली आहे.", "High"),
            ("रस्त्याच्या कडेला पादचाऱ्यांसाठी रस्ता नसल्याने विद्यार्थ्यांना धोकादायक प्रवास करावा लागतो.", "Medium"),
            ("पावसाळ्यात रपट्यावरून पाणी वाहत असल्याने आठवडाभर गावातील मुले शाळेत जाऊ शकत नाहीत.", "High"),
            ("रस्ता रुंदीकरणात नाल्या तोडल्यामुळे पावसाचे पाणी लोकांच्या घरांमध्ये शिरत आहे.", "Medium"),
            ("मागासवर्गीय वस्तीतील अंतर्गत रस्त्याचे खडीकरण आणि काँक्रीटीकरण अजूनही प्रलंबित आहे.", "Low")
        ],
        "hi": [
            ("गांव को मुख्य मार्ग से जोड़ने वाली डामर सड़क पूरी तरह टूट चुकी है और गड्ढों में तब्दील हो गई है।", "High"),
            ("बरसात में नाले की पुलिया बह जाने से गांव का संपर्क तहसील मुख्यालय से कट गया है।", "High"),
            ("खेतों को जाने वाले कच्चे रास्ते में दलदल हो गया है, ट्रैक्टर भी नहीं निकल पा रहे।", "Medium"),
            ("सड़क खराब होने के कारण रोडवेज बस ने गांव आना बंद कर दिया है, छात्रों को परेशानी है।", "High"),
            ("गांव की मुख्य गली में बना सीसी रोड जगह-जगह से धंस गया है और सरिया बाहर आ गया है।", "Medium"),
            ("कच्चे रास्ते पर धूल उड़ने से आसपास के घरों में सांस के मरीजों को भारी तकलीफ हो रही है।", "Low"),
            ("गांव के प्रवेश द्वार पर पानी भरने से झील जैसा नजारा बन जाता है, पैदल चलना मुश्किल है।", "Medium"),
            ("भारी ट्रकों की आवाजाही से प्रधानमंत्री ग्राम सड़क योजना की सड़क छह महीने में ही उखड़ गई।", "Medium"),
            ("स्कूल के पास वाहन तेज गति से दौड़ते हैं, बच्चों की सुरक्षा हेतु स्पीड ब्रेकर बनाए जाएं।", "Medium"),
            ("नहर की पटरी वाली सड़क पर रेलिंग नहीं होने से रात में गाड़ियां नहर में गिरने का अंदेशा है।", "High"),
            ("पुलिया का स्लैब टूट गया है और गहरा गड्ढा बन गया है, कभी भी बड़ा हादसा हो सकता है।", "High"),
            ("संपर्क मार्ग पर नुकीले पत्थर बिखरे पड़े हैं जिससे आए दिन मोटरसाइकिल के टायर फट रहे हैं।", "Low"),
            ("अंधे मोड़ पर कोई साइन बोर्ड या रिफ्लेक्टर नहीं लगा है, दुर्घटनाएं आम हो गई हैं।", "Low"),
            ("पहाड़ी रास्ते पर भारी मलबा गिरने से रास्ता बंद हो गया है, जेसीबी भेजकर साफ कराएं।", "High"),
            ("ठेकेदार ने सड़क की गिट्टी डालकर छोड़ दी है, डाामरीकरण का काम छह महीने से बंद है।", "Medium"),
            ("तूफान से पुराना नीम का पेड़ मुख्य मार्ग पर गिर गया है जिससे रास्ता अवरुद्ध है।", "High"),
            ("सड़क के किनारे पटरी न होने से पैदल चलने वाले राहगीर दुर्घटना का शिकार हो रहे हैं।", "Medium"),
            ("हल्की बारिश में ही रपटा डूब जाता है जिससे दूध और सब्जी उत्पादक बाजार नहीं जा पाते।", "High"),
            ("सड़क निर्माण के दौरान पानी की निकासी का ध्यान नहीं रखा गया जिससे जलभराव हो रहा है।", "Medium"),
            ("नई बस्ती में अभी तक खड़ंजा या नाली नहीं बनी है, बरसात में घरों से निकलना दूभर है।", "Low")
        ]
    },
    "Education": {
        "en": [
            ("Zilla Parishad primary school classroom roof leaking badly during classes in monsoon.", "High"),
            ("No mathematics or science teacher posted in village high school for last eight months.", "High"),
            ("Girls toilet in school is broken, unusable and without water, causing girls to drop out.", "High"),
            ("Anganwadi centre building is dilapidated with cracked walls, dangerous for toddlers.", "High"),
            ("School has no electricity connection and children sit in sweltering heat during summer.", "Medium"),
            ("Desks and benches broken, primary school children forced to sit on damp floor.", "Medium"),
            ("Midday meal quality is substandard and grain stored in damp room with insects.", "High"),
            ("Computer laboratory has 10 computers but none work due to lack of power backup.", "Low"),
            ("School compound wall collapsed, stray cattle and dogs entering school premises.", "Medium"),
            ("Library room has no books or study material for competitive exam preparation.", "Low"),
            ("Playground is full of thorns, stones and wild shrubs, no sports facility available.", "Low"),
            ("Special educator not assigned for children with disabilities in the cluster.", "Medium"),
            ("Drinking water facility in school is non-potable, borewell water has foul smell.", "High"),
            ("Single teacher managing five classes simultaneously, academic performance suffering.", "High"),
            ("School bell and PA system non-functional, no basic stationery provided.", "Low"),
            ("Science laboratory lacks test tubes, chemicals and basic demonstration apparatus.", "Medium"),
            ("Anganwadi helper post vacant for over a year, midday snack preparation delayed.", "Medium"),
            ("Fans not working in classrooms, wiring burnt during short circuit.", "Medium"),
            ("Sports equipment sanctioned under Samagra Shiksha has not reached the school.", "Low"),
            ("Rainwater enters classrooms due to low plinth level of the school building.", "High")
        ],
        "mr": [
            ("जिल्हा परिषद प्राथमिक शाळेचे छत पावसाळ्यात गळत असून विद्यार्थ्यांना वर्गात बसता येत नाही.", "High"),
            ("गावातील माध्यमिक शाळेत गणित आणि इंग्रजी विषयाला गेल्या एका वर्षापासून शिक्षकच नाहीत.", "High"),
            ("शाळेतील मुलींचे स्वतंत्र स्वच्छतागृह तुटलेले असून पाण्याची सोय नसल्याने मुली शाळा सोडत आहेत.", "High"),
            ("अंगणवाडी इमारतीच्या भिंतींना मोठ्या भेगा पडल्या असून इमारत धोकादायक स्थितीत आहे.", "High"),
            ("शाळेत वीज पुरवठा नसल्याने उकाड्यामुळे चिमुकल्या विद्यार्थ्यांचे हाल होत आहेत.", "Medium"),
            ("शाळेतील बाकडी तुटलेली असून विद्यार्थ्यांना ओलसर जमिनीवर पोत्यावर बसावे लागत आहे.", "Medium"),
            ("शालेय पोषण आहाराची (माध्यान्ह भोजन) गुणवत्ता अत्यंत निकृष्ट असून किडे निघत आहेत.", "High"),
            ("डिजिटल स्कूलचे संगणक बंद पडले असून ऑपरेटर नसल्याने धूळ खात पडून आहेत.", "Low"),
            ("शाळेची संरक्षक भिंत पडल्याने मोकाट जनावरे आणि कुत्रे थेट शाळेच्या आवारात शिरतात.", "Medium"),
            ("शाळेच्या वाचनालयात कोणतीही स्पर्धा परीक्षेची पुस्तके व वर्तमानपत्रे उपलब्ध नाहीत.", "Low"),
            ("शाळेच्या क्रीडांगणावर काटेरी झुडुपे व खड्डे असल्याने मुलांना खेळायला जागा नाही.", "Low"),
            ("दिव्यांग विद्यार्थ्यांसाठी शाळेत रॅम्प किंवा विशेष शिक्षकाची सोय उपलब्ध नाही.", "Medium"),
            ("शाळेतील विद्यार्थ्यांना पिण्यासाठी स्वच्छ पाण्याची सोय नाही, विहिरीचे अस्वच्छ पाणी प्यावे लागते.", "High"),
            ("पहिली ते चौथीच्या चारही वर्गांना शिकवण्यासाठी फक्त एकच शिक्षक असल्याने अभ्यासाचे नुकसान होत आहे.", "High"),
            ("शाळेत ब्लॅकबोर्ड आणि शैक्षणिक साहित्य नसल्याने अध्यापनात अडचणी येत आहेत.", "Low"),
            ("विज्ञानाचे प्रयोग करण्यासाठी शाळेत प्रयोगशाळा किंवा साहित्याची कमतरता आहे.", "Medium"),
            ("अंगणवाडी मदतनीस पद रिक्त असल्याने बालकांना वेळेवर खाऊ आणि पोषण आहार मिळत नाही.", "Medium"),
            ("वर्गातील पंखे बंद आहेत, वीज जोडणीची वायर जळालेली असून दुरुस्ती झालेली नाही.", "Medium"),
            ("क्रीडा साहित्याचे अनुदान मंजूर होऊनही शाळेला अद्याप खेळ साहित्य मिळालेले नाही.", "Low"),
            ("शाळेच्या अंगणात पाणी साचल्यामुळे वर्गखोल्यांमध्ये पाणी शिरून दप्तरे भिजतात.", "High")
        ],
        "hi": [
            ("प्राथमिक विद्यालय की छत से पानी टपक रहा है, बारिश में बच्चों को बैठना मुश्किल हो गया है।", "High"),
            ("हाई स्कूल में गणित और विज्ञान के शिक्षक नहीं हैं जिससे बोर्ड परीक्षा की तैयारी प्रभावित हो रही है।", "High"),
            ("स्कूल में छात्राओं के लिए शौचालय चालू हालत में नहीं है, पानी का कनेक्शन तक नहीं है।", "High"),
            ("आंगनवाड़ी केंद्र का जर्जर कमरा कभी भी गिर सकता है, नन्हें बच्चों की जान को खतरा है।", "High"),
            ("कक्षाओं में पंखे नहीं चल रहे हैं, भीषण गर्मी में बच्चों की तबीयत खराब हो रही है।", "Medium"),
            ("स्कूल में डेस्क-बेंच नहीं हैं, छात्र जमीन पर टाट-पट्टी बिछाकर बैठने को मजबूर हैं।", "Medium"),
            ("मिड-डे मील में घटिया अनाज दिया जा रहा है और भोजन में स्वच्छता का बिल्कुल ध्यान नहीं रखा जाता।", "High"),
            ("कंप्यूटर लैब में लगे सिस्टम ऑपरेटर न होने के कारण महीनों से ताले में बंद हैं।", "Low"),
            ("स्कूल की बाउंड्री वॉल टूटी हुई है जिससे आवारा मवेशी परिसर में घूमते रहते हैं।", "Medium"),
            ("पुस्तकालय में बच्चों के पढ़ने के लिए सामान्य ज्ञान और पाठ्यक्रम की नई किताबें नहीं हैं।", "Low"),
            ("स्कूल के खेल मैदान में जंगली घास उग आई है, बच्चों के खेलने की कोई व्यवस्था नहीं।", "Low"),
            ("विशेष आवश्यकता वाले बच्चों के लिए स्कूल में रैंप और व्हीलचेयर की सुविधा नहीं है।", "Medium"),
            ("स्कूल के वाटर कूलर का फिल्टर खराब है और बच्चे गंदा पानी पीने को विवश हैं।", "High"),
            ("पांच कक्षाओं के लिए सिर्फ एक शिक्षक तैनात हैं, पढ़ाई का स्तर लगातार गिर रहा है।", "High"),
            ("कक्षाओं में ब्लैकबोर्ड टूट चुके हैं और चॉक-डस्टर तक उपलब्ध नहीं रहता।", "Low"),
            ("साइंस प्रैक्टिकल के लिए बेसिक उपकरण नहीं हैं, सिर्फ थ्योरी पढ़ाई जा रही है।", "Medium"),
            ("आंगनवाड़ी कार्यकत्री कई दिनों से अनुपस्थित रहती हैं, टीकाकरण की जानकारी नहीं मिलती।", "Medium"),
            ("शॉर्ट सर्किट के बाद क्लास की वायरिंग जल गई, बिजली विभाग ने ठीक नहीं किया।", "Medium"),
            ("खेलकूद की किट अभी तक विद्यालय को प्राप्त नहीं हुई है, खेलकूद बंद है।", "Low"),
            ("बरसात में स्कूल के कमरों में पानी भर जाता है, किताबें और दस्तावेज खराब हो जाते हैं।", "High")
        ]
    },
    "Healthcare": {
        "en": [
            ("Primary Health Centre (PHC) doctor is consistently absent during night emergencies.", "High"),
            ("Anti-snake venom and anti-rabies vaccines not in stock at sub-centre despite snakebite cases.", "High"),
            ("108 ambulance took three hours to arrive, pregnant woman gave birth on the roadside.", "High"),
            ("Basic medicines for fever, blood pressure and diabetes are completely out of stock.", "High"),
            ("Health sub-centre has been locked for two months because ANM nurse was transferred.", "High"),
            ("Dengue and viral fever spreading rapidly in village, immediate medical camp required.", "High"),
            ("Pathology lab testing machine broken, patients forced to travel 35 km to city for blood test.", "Medium"),
            ("No female doctor or gynecologist available for maternity checkups in the entire taluka cluster.", "High"),
            ("Vaccination drive for infants postponed three times due to refrigerator breakdown.", "Medium"),
            ("PHC building has no backup generator, deliveries performed under mobile torchlight during blackout.", "High"),
            ("Expired medicines being distributed at the village health post, needs urgent probe.", "High"),
            ("No stretcher or wheelchair available at the entrance of the rural dispensary.", "Low"),
            ("Water supply cut off to the health centre toilet, patients facing severe unhygienic conditions.", "Medium"),
            ("Malaria fogging and mosquito spraying has not been conducted before post-monsoon season.", "Medium"),
            ("Tuberculosis patients not receiving monthly nutritional kit under government scheme.", "Medium"),
            ("Health worker not conducting regular home visits for elderly bedridden patients.", "Low"),
            ("Bio-medical waste discarded openly behind the hospital building near cow shed.", "High"),
            ("Blood pressure monitor and pulse oximeter at the wellness centre are broken.", "Low"),
            ("Dental chair non-functional for past two years, dentist sitting idle.", "Low"),
            ("Lack of snakebite awareness posters or emergency contact numbers at panchayat hall.", "Low")
        ],
        "mr": [
            ("प्राथमिक आरोग्य केंद्रात (PHC) रात्रीच्या वेळी डॉक्टर हजर नसतात, आणीबाणीत रुग्ण दगावतात.", "High"),
            ("उपकेंद्रात सर्पदंशाचे इंजेक्शन (अँटी व्हेनम) आणि रेबीजची लस उपलब्ध नाही, तातडीने पुरवठा करा.", "High"),
            ("१०८ रुग्णवाहिका वेळेवर न आल्यामुळे प्रसूतीसाठी निघालेल्या महिलेचे रस्त्यातच बाळंतपण झाले.", "High"),
            ("आरोग्य केंद्रात ताप, खोकला, रक्तदाब आणि मधुमेहाच्या गोळ्यांचा खडखडाट असून औषधे नाहीत.", "High"),
            ("आरोग्य उपकेंद्र गेल्या दोन महिन्यांपासून कुलूपबंद असून नर्सची बदली झाल्याने उपचार बंद आहेत.", "High"),
            ("गावात डेंग्यू आणि चिकुनगुनियाची साथ पसरली असून आरोग्य विभागाने तातडीने वैद्यकीय शिबीर लावावे.", "High"),
            ("रक्त तपासणीचे यंत्र बंद पडल्याने साध्या रक्ताच्या तपासणीसाठी तालुक्याला ३० किमी जावे लागते.", "Medium"),
            ("गरोदर मातांची तपासणी करण्यासाठी स्त्रीरोगतज्ज्ञ किंवा महिला डॉक्टर उपलब्ध नाहीत.", "High"),
            ("लस साठवणुकीचा फ्रिज बंद पडल्याने बालकांचे नियमित लसीकरण महिनाभरापासून रखडले आहे.", "Medium"),
            ("आरोग्य केंद्रात जनरेटर नसल्याने रात्री भारनियमनात मेणबत्ती आणि टॉर्चच्या प्रकाशात प्रसूती करावी लागते.", "High"),
            ("आरोग्य उपकेंद्रात मुदत संपलेली (एक्स्पायरी) औषधे वाटल्याचा प्रकार उघडकीस आला आहे.", "High"),
            ("रुग्णालयात वृद्ध आणि गंभीर रुग्णांसाठी व्हीलचेअर किंवा स्ट्रेचरची सुविधा उपलब्ध नाही.", "Low"),
            ("दवाखान्यातील स्वच्छतागृहात पाण्याची सोय नसल्याने रुग्णांची अत्यंत गैरसोय होत आहे.", "Medium"),
            ("डासांचा प्रादुर्भाव वाढूनही ग्रामपंचायत आणि आरोग्य विभागाने धूर फवारणी केलेली नाही.", "Medium"),
            ("क्षयरोग (टीबी) रुग्णांना मिळणारा पोषण आहार आणि आर्थिक मदत अनेक महिन्यांपासून मिळालेली नाही.", "Medium"),
            ("आशा स्वयंसेविका आणि आरोग्य सेवक घराघरांत येऊन आजारी लोकांची विचारपूस करत नाहीत.", "Low"),
            ("रुग्णालयातील सुया आणि जैविक कचरा उघड्यावर फेकला जात असल्याने जनावरांना धोका आहे.", "High"),
            ("आरोग्य वर्धिनी केंद्रातील बीपी मशीन आणि थर्मामीटर नादुरुस्त झाले आहेत.", "Low"),
            ("दंतचिकित्सक आहेत पण दातांचे युनिट बंद असल्याने रुग्णांना खाजगी दवाखान्यात जावे लागते.", "Low"),
            ("आरोग्य केंद्राबाहेर आपत्कालीन रुग्णवाहिकेचा नंबर आणि कर्तव्यावरील डॉक्टरांचा तक्ता नाही.", "Low")
        ],
        "hi": [
            ("प्राथमिक स्वास्थ्य केंद्र पर रात में कोई डॉक्टर मौजूद नहीं रहता, आपातकाल में मरीज तड़पते हैं।", "High"),
            ("सांप के काटने की दवा (एंटी-वेनम) और कुत्ते के काटने का टीका अस्पताल में उपलब्ध नहीं है।", "High"),
            ("१०८ एंबुलेंस को फोन करने पर दो घंटे बाद भी गाड़ी नहीं पहुंची, मरीज की हालत नाजुक है।", "High"),
            ("अस्पताल में बुखार, दर्द और बीपी की बुनियादी दवाइयां खत्म हैं, बाहर से खरीदनी पड़ रही हैं।", "High"),
            ("स्वास्थ्य उपकेंद्र में महीनों से ताला लगा है क्योंकि एएनएम का तबादला हो गया है।", "High"),
            ("गांव में डेंगू और मलेरिया का प्रकोप फैल गया है, तुरंत मेडिकल टीम और कैंप भेजा जाए।", "High"),
            ("खून और पेशाब की जांच की मशीन खराब पड़ी है, जांच के लिए शहर जाना पड़ता है।", "Medium"),
            ("गर्भवती महिलाओं की डिलीवरी के लिए महिला चिकित्सक या प्रशिक्षित दाई की व्यवस्था नहीं है।", "High"),
            ("वैक्सीन रखने वाला डीप फ्रीजर खराब होने से बच्चों का नियमित टीकाकरण रुक गया है।", "Medium"),
            ("बिजली कटने पर अस्पताल में अंधेरा छा जाता है, इनवर्टर की बैटरी खराब हो चुकी है।", "High"),
            ("अस्पताल में एक्सपायरी डेट की दवाएं बांटी जा रही हैं, इसकी जांच होनी चाहिए।", "High"),
            ("बुजुर्ग मरीजों को अंदर ले जाने के लिए स्ट्रेचर या व्हीलचेयर तक नहीं है।", "Low"),
            ("अस्पताल के बाथरूम में नल सूखा पड़ा है जिससे गंदगी और बदबू का आलम है।", "Medium"),
            ("मच्छरों को मारने के लिए कीटनाशक दवा का छिड़काव महीनों से गांव में नहीं हुआ।", "Medium"),
            ("टीबी के मरीजों को पोषण योजना का पैसा पिछले तीन महीने से बैंक खाते में नहीं आया।", "Medium"),
            ("स्वास्थ्य कार्यकर्ता गांवों का दौरा नहीं करते, स्वास्थ्य योजनाओं का प्रचार नहीं होता।", "Low"),
            ("अस्पताल का बायोमेडिकल कचरा खुले में फेंका जा रहा है जिससे संक्रमण का खतरा है।", "High"),
            ("हेल्थ सेंटर की बीपी नापने की मशीन गलत रीडिंग दे रही है, नई मशीन दी जाए।", "Low"),
            ("दांतों के डॉक्टर आते हैं पर औजार न होने से सिर्फ दवा लिखकर लौटा देते हैं।", "Low"),
            ("इमरजेंसी बोर्ड पर डॉक्टरों की ड्यूटी का चार्ट और फोन नंबर नहीं लिखा है।", "Low")
        ]
    },
    "Sanitation": {
        "en": [
            ("Open drainage gutters overflowing and stagnant sewage water entering residential courtyards.", "High"),
            ("Massive garbage dump created at village entrance emitting unbearable stench and flies.", "High"),
            ("Public community toilet block is completely choked, dirty and abandoned without water.", "High"),
            ("Solid waste collection vehicle does not come to interior bastis, villagers dump waste in open.", "Medium"),
            ("Dead animal carcass left near public well for three days, no panchayat worker cleaning it.", "High"),
            ("Plastic waste and polythene choking village stormwater nullah, causing flood risk.", "Medium"),
            ("Lack of dustbins in weekly village market leads to rotten vegetables rotting on roads.", "Low"),
            ("Septic tank of community toilet leaking into adjacent farm, destroying vegetable crop.", "High"),
            ("Panchayat has not employed sanitation workers, sweeping done once a month only.", "Medium"),
            ("Public urinals constructed under Swachh Bharat have no roof, door or water tap.", "Medium"),
            ("Mosquito breeding in stagnant puddles across the village, foul odor making living difficult.", "Medium"),
            ("Biogas plant installed for waste treatment has leaked slurry into the village lane.", "Medium"),
            ("Open defecation rampant near river bank because individual toilets lack soak pits.", "High"),
            ("Gram panchayat tractor for waste transport has broken axle and is parked for months.", "Low"),
            ("Sanitary napkin disposal mechanism absent in school and public toilets.", "Medium"),
            ("Drain cleaning silt left piled up on both sides of road for weeks without disposal.", "Medium"),
            ("Cattle dung heaps occupying half the village street, spreading worms and flies.", "Low"),
            ("Crematorium ground has overgrown weeds and no proper waste bins or cleaning staff.", "Low"),
            ("Industrial effluent tanker illegally discharging toxic chemical wastewater into village drain.", "High"),
            ("No door on ladies public toilet chamber, total lack of privacy and dignity.", "High")
        ],
        "mr": [
            ("गावातील उघडी गटारे तुंबली असून सांडपाणी थेट लोकांच्या घरांसमोर आणि अंगणात शिरत आहे.", "High"),
            ("गावाच्या वेशीवर कचऱ्याचे मोठे ढीग साचले असून दुर्गंधीमुळे श्वास घेणे कठीण झाले आहे.", "High"),
            ("सार्वजनिक शौचालय ब्लॉक पूर्णपणे तुंबलेला, अस्वच्छ असून पाण्याची सोय नसल्याने कुलूप ठोकले आहे.", "High"),
            ("ग्रामपंचायतीची घंटागाडी दलित वस्तीत कचरा संकलनासाठी येत नाही, कचरा रस्त्यावर फेकावा लागतो.", "Medium"),
            ("विहिरीजवळ मृत जनावर पडलेले असून तीन दिवसांपासून ग्रामपंचायतीने उचलले नाही.", "High"),
            ("गावातील मुख्य नाल्यात प्लॅस्टिक पिशव्या आणि कचरा अडकल्याने पावसाचे पाणी तुंबले आहे.", "Medium"),
            ("आठवडी बाजार भरणाऱ्या मैदानात कचराकुंड्या नसल्याने सडलेल्या भाज्या रस्त्यावर पडल्या आहेत.", "Low"),
            ("सार्वजनिक शौचालयाच्या सेप्टिक टाकीची गळती शेतात होऊन भाजीपाल्याचे पीक नासले आहे.", "High"),
            ("गावात सफाई कामगार वेळेवर येत नसून महिन्याभरातून एकदाच रस्त्यांची झाडलोट केली जाते.", "Medium"),
            ("स्वच्छ भारत अंतर्गत बांधलेल्या मुतारीला दरवाजे आणि नळ नसल्याने ती निरुपयोगी झाली आहे.", "Medium"),
            ("सांडपाणी साचल्यामुळे डासांचा प्रचंड प्रादुर्भाव झाला असून आजारपण वाढले आहे.", "Medium"),
            ("बायोगॅस प्रकल्पाची स्लरी गळती होऊन गावातील रस्त्यावर घाण पसरली आहे.", "Medium"),
            ("घरोघरी शौचालय बांधले तरी शोषखड्डा न दिल्याने नदीकाठी उघड्यावर शौचास जावे लागते.", "High"),
            ("कचरा वाहून नेणारा ग्रामपंचायतीचा ट्रॅक्टर नादुरुस्त असल्याने कचरा उचलणे बंद झाले आहे.", "Low"),
            ("शाळा आणि सार्वजनिक शौचालयात सॅनिटरी नॅपकिन विल्हेवाट लावण्यासाठी इन्सिनरेटर नाही.", "Medium"),
            ("गटारातील गाळ काढून रस्त्याच्या दुतर्फा आठवडाभर तसाच ठेवल्याने दुर्गंधी सुटली आहे.", "Medium"),
            ("रस्त्यावर शेणाचे ढीग साचल्याने रस्ता अरुंद झाला असून दुर्गंधी आणि माशांचा त्रास होतो.", "Low"),
            ("गावातील स्मशानभूमीत झाडेझुडुपे माजली असून कचरा टाकण्याची कोणतीही सोय नाही.", "Low"),
            ("एमआयडीसीतील टँकरने गावातील नाल्यात रासायनिक सांडपाणी सोडल्याने पाण्याचा रंग बदलला आहे.", "High"),
            ("महिलांच्या सार्वजनिक शौचालयाची कडी आणि दरवाजा तुटल्यामुळे महिलांना वापरता येत नाही.", "High")
        ],
        "hi": [
            ("गांव की नालियां जाम होने से गंदा नाबदान का पानी सड़कों और घरों के सामने बह रहा है।", "High"),
            ("गांव के मुख्य रास्ते पर कचरे का पहाड़ बन गया है, बदबू से वहां से गुजरना दूभर है।", "High"),
            ("सामुदायिक शौचालय पूरी तरह गंदगी से भरा है, नल में पानी नहीं है और ताला लटका है।", "High"),
            ("कूड़ा उठाने वाली गाड़ी अंदर की गलियों में नहीं जाती जिससे लोग खुले में कचरा फेंकते हैं।", "Medium"),
            ("पीने के कुएं के पास मरा हुआ मवेशी पड़ा है, दुर्गंध फैल रही है और कोई उठाने नहीं आया।", "High"),
            ("प्लास्टिक कचरे की वजह से बरसाती नाला चोक हो गया है, पानी ओवरफ्लो होकर घरों में जा रहा।", "Medium"),
            ("बाजार स्थल पर डस्टबिन नहीं रखे गए हैं, सड़ी हुई सब्जियां वहीं सड़कर कीचड़ बना रही हैं।", "Low"),
            ("शौचालय के सोखता गड्ढे से गंदा पानी रिसकर पड़ोस के खेत में जा रहा है, फसल खराब हो रही।", "High"),
            ("सफाई कर्मचारी नियमित रूप से झाड़ू लगाने नहीं आते, गलियों में धूल और कूड़ा बिखरा है।", "Medium"),
            ("स्वच्छ भारत मिशन का यूरिनल बिना दरवाजे और बिना पानी के बेकार पड़ा हुआ है।", "Medium"),
            ("नालियों का पानी रुकने से मच्छरों की भरमार है, मलेरिया और डेंगू का खतरा मंडरा रहा है।", "Medium"),
            ("गोबर गैस प्लांट की नाली टूटने से गंदगी सीधे सड़क पर बह रही है।", "Medium"),
            ("गांव में व्यक्तिगत शौचालयों के गड्ढे भर गए हैं और खाली कराने का कोई साधन नहीं है।", "High"),
            ("कचरा फेंकने वाली ट्राली का पहिया पंचर है, पंद्रह दिन से कचरा नहीं उठा।", "Low"),
            ("स्कूल और सार्वजनिक स्थानों पर महिलाओं के लिए सेनेटरी पैड निस्तारण की मशीन नहीं है।", "Medium"),
            ("नाली की सफाई के बाद निकाला गया कीचड़ सड़क पर ही छोड़ दिया गया जो सूखकर उड़ रहा है।", "Medium"),
            ("रास्ते में गोबर के ढेर लगे हैं जिससे निकलने में दिक्कत होती है और बदबू आती है।", "Low"),
            ("श्मशान घाट पर साफ-सफाई की कोई व्यवस्था नहीं है, चारों तरफ गंदगी फैली रहती है।", "Low"),
            ("पास की फैक्ट्री का जहरीला केमिकल नाले में बहाया जा रहा है जिससे मवेशी बीमार हो रहे।", "High"),
            ("महिलाओं के सार्वजनिक शौचालय का दरवाजा टूटा हुआ है जिससे महिलाएं उसका उपयोग नहीं कर पा रहीं।", "High")
        ]
    },
    "Electricity": {
        "en": [
            ("Distribution transformer (DP) burnt down three days ago, leaving entire village in total darkness.", "High"),
            ("Extreme low voltage burning agricultural pumpsets and home refrigerators continuously.", "High"),
            ("High tension 11KV wire snapped and hanging dangerously low over the village playground.", "High"),
            ("Frequent unscheduled power cuts of 12 to 14 hours daily disrupting irrigation during sowing.", "High"),
            ("Electric pole is heavily tilted towards a residential house, likely to collapse in rain.", "High"),
            ("Streetlights on the main road are broken and non-functional for past six months.", "Low"),
            ("Agricultural electricity meter burned out, MSEDCL charging exorbitant estimated bills.", "Medium"),
            ("Electricity substation staff not answering emergency call phone during power failure.", "Medium"),
            ("Open fuse box on DP pole within easy reach of cattle, sparking during windy conditions.", "High"),
            ("Three-phase power supplied only for 4 hours at night, making daytime farm irrigation impossible.", "Medium"),
            ("Solar street lights installed under government scheme stopped working due to stolen batteries.", "Medium"),
            ("Lightning strike damaged village feeder line, power cut for 48 hours without restoration.", "High"),
            ("Sparks emitting continuously from transformer oil leak near the weekly vegetable market.", "High"),
            ("New electric connection application for tubewell pending with power board for two years.", "Low"),
            ("Voltage fluctuation damaged computers and printer in Gram Panchayat office.", "Medium"),
            ("Loose hanging wires across farm boundaries creating electric shock hazard for bullocks.", "High"),
            ("Electricity bill counters far away, villagers forced to lose daily wage to pay bills in cash.", "Low"),
            ("Phase imbalance causing single phase in half the village, fans running at snail speed.", "Medium"),
            ("Insulator on high tension line cracked, producing loud humming sound and frequent tripping.", "Medium"),
            ("Overloaded DP tripping every ten minutes in the evening peak hours.", "High")
        ],
        "mr": [
            ("गावातील वीज ट्रान्सफॉर्मर (डीपी) जळून खाक झाला असून गेल्या चार दिवसांपासून संपूर्ण गाव अंधारात आहे.", "High"),
            ("अतिशय कमी दाबाने (लो व्होल्टेज) वीज येत असल्याने शेतातील पाण्याच्या मोटारी जळून लाखो रुपयांचे नुकसान झाले.", "High"),
            ("११ केव्हीची उच्च दाबाची वीज तार तुटून रस्त्यावर लोबकळत असून कधीही मोठा अपघात होऊ शकतो.", "High"),
            ("पिकांना पाणी देण्याच्या काळात दररोज १२ ते १४ तास अघोषित भारनियमन केले जात आहे.", "High"),
            ("विजेचा सिमेंटचा खांब घराच्या दिशेने वाकला असून वादळी पावसात घरावर कोसळण्याची भीती आहे.", "High"),
            ("गावातील मुख्य रस्त्यावरील सर्व पथदिवे (स्ट्रीट लाईट) गेल्या सहा महिन्यांपासून बंद आहेत.", "Low"),
            ("शेतीपंपाचा मीटर जळून गेला तरी महावितरणने भरमसाठ अंदाजे बिल पाठवले आहे.", "Medium"),
            ("वीज उपकेंद्रात फोन लावला तरी कर्मचारी फोन उचलत नाहीत किंवा उडवाउडवीची उत्तरे देतात.", "Medium"),
            ("डीपीची फ्यूज पेटी उघडी असून गुरांना विजेचा शॉक लागण्याचा गंभीर धोका निर्माण झाला आहे.", "High"),
            ("शेतकऱ्यांना शेतीसाठी फक्त रात्रीच्या वेळी ३ तास वीज दिली जात असल्याने शेतात साप-विंचवाचा धोका आहे.", "Medium"),
            ("गावात बसवलेले सौर पथदिवे (सोलर लाईट) बॅटरी चोरीला गेल्यामुळे बंद पडले आहेत.", "Medium"),
            ("विजांच्या कडकडाटाने वीज वाहिनी तुटल्यामुळे दोन दिवसांपासून पाणीपुरवठा आणि पिठाची गिरणी बंद आहे.", "High"),
            ("ट्रान्सफॉर्मरमधून ऑईल गळती होत असून सातत्याने आगीच्या ठिणग्या उडत आहेत.", "High"),
            ("विहिरीच्या नवीन वीज जोडणीसाठी डिमांड नोट भरून दोन वर्षे झाली तरी खांब व वायर मिळाली नाही.", "Low"),
            ("व्होल्टेजच्या चढउतारामुळे ग्रामपंचायतीचा संगणक आणि इनव्हर्टर जळून निकामी झाले आहे.", "Medium"),
            ("शेत रस्त्यावरून जाणाऱ्या तारा खाली आल्याने ऊस भरलेल्या वाहनाला शॉक लागण्याची शक्यता आहे.", "High"),
            ("वीज बिल भरण्यासाठी तालुक्याला जावे लागते, गावात बिल भरणा केंद्र सुरू करावे.", "Low"),
            ("गावातील एका फेजचा वीज पुरवठा खंडित झाल्याने अर्ध्या गावात अंधार आणि पंखे बंद आहेत.", "Medium"),
            ("उच्च दाबाच्या पोलवरील इन्सुलेटर फुटल्यामुळे वारंवार ट्रिपिंग होत असून वीजपुरवठा खंडित होतो.", "Medium"),
            ("ओव्हरलोडमुळे संध्याकाळी दर दहा मिनिटांनी डीपी उडते आणि गाव अंधारात जाते.", "High")
        ],
        "hi": [
            ("गांव का ट्रांसफार्मर फुक गया है और पूरा गांव पिछले तीन दिनों से घने अंधेरे में डूबा है।", "High"),
            ("इतना कम वोल्टेज आ रहा है कि पंखे तक नहीं घूम रहे और पानी की मोटरें जल रही हैं।", "High"),
            ("हाई टेंशन ११ हजार वोल्ट का तार टूटकर जमीन के पास झूल रहा है, कभी भी जानलेवा हादसा हो सकता है।", "High"),
            ("फसल की सिंचाई के समय दिन में १२-१२ घंटे की बिजली कटौती की जा रही है, फसल सूख रही है।", "High"),
            ("बिजली का खंभा बीच से चटक कर एक मकान की छत की तरफ झुक गया है, कभी भी गिर सकता है।", "High"),
            ("गांव की गलियों की सभी स्ट्रीट लाइटें खराब हैं, रात में महिलाओं का निकलना मुश्किल है।", "Low"),
            ("ट्यूबवेल का मीटर खराब पड़ा है और बिजली विभाग मनमाना भारी बिल भेज रहा है।", "Medium"),
            ("बिजली सबस्टेशन पर कोई शिकायत सुनने वाला नहीं है, नंबर हमेशा व्यस्त या बंद आता है।", "Medium"),
            ("ट्रांसफार्मर की खुली कटिया और नंगे तार से आए दिन आवारा पशुओं को करंट लग रहा है।", "High"),
            ("किसानों को केवल रात में २ घंटे थ्री-फेज बिजली मिल रही है, रात में खेतों में सांपों का खतरा रहता है।", "Medium"),
            ("गांव में लगी सोलर लाइटों की बैटरी चोरी हो गई है और खंभे शोपीस बनकर रह गए हैं।", "Medium"),
            ("आंधी-तूफान में तार टूट जाने से ४८ घंटे से बिजली गुल है, आटा चक्की और नलकूप बंद हैं।", "High"),
            ("ट्रांसफार्मर से तेल का रिसाव हो रहा है और भयानक चिंगारियां निकल रही हैं।", "High"),
            ("नया बिजली कनेक्शन लेने के लिए साल भर से विभाग के चक्कर काट रहे हैं, कोई सुनवाई नहीं।", "Low"),
            ("अचानक हाई वोल्टेज आने से गांव के दर्जनों टीवी, फ्रिज और पंखे जलकर खाक हो गए।", "Medium"),
            ("खेतों के ऊपर से गुजर रहे ढीले तार कंबाइन हार्वेस्टर और ट्रैक्टर से टकरा सकते हैं।", "High"),
            ("बिजली बिल जमा करने के लिए तहसील मुख्यालय जाना पड़ता है, गांव में सीएससी पर व्यवस्था की जाए।", "Low"),
            ("सिंगल फेज उड़ने की वजह से गांव के एक हिस्से में लाइट है और बाकी हिस्से में अंधेरा।", "Medium"),
            ("खंभे का इंसुलेटर खराब होने से लगातार स्पार्किंग होती है और ट्रिपिंग की समस्या बनी रहती है।", "Medium"),
            ("लोड बढ़ने पर शाम होते ही ट्रांसफार्मर ट्रिप हो जाता है और बच्चे पढ़ाई नहीं कर पाते।", "High")
        ]
    }
}

# Ambiguous / Low-confidence / Edge cases for confidence benchmarking
EDGE_CASE_COMPLAINTS = [
    {"text": "नमस्कार साहेब, आमच्या अर्जाचे काय झाले कृपया सांगा.", "expected": "Uncertain", "lang": "mr", "severity": "Low"},
    {"text": "Hello, I want information regarding the scheme status.", "expected": "Uncertain", "lang": "en", "severity": "Low"},
    {"text": "कृपया गांव के विकास कार्य में तेजी लाएं, बहुत धीमा काम चल रहा है.", "expected": "Uncertain", "lang": "hi", "severity": "Low"},
    {"text": "ग्रामसेवकाची भेट होत नाही, सही करण्यासाठी दांडी मारतात.", "expected": "Uncertain", "lang": "mr", "severity": "Low"},
    {"text": "Officer was rude when I asked about my family pension document.", "expected": "Uncertain", "lang": "en", "severity": "Low"},
    {"text": "जय महाराष्ट्र, पुढच्या आठवड्यात ग्रामसभा आयोजित करावी ही विनंती.", "expected": "Uncertain", "lang": "mr", "severity": "Low"},
    {"text": "Weather is very bad today and raining heavily in our taluka.", "expected": "Uncertain", "lang": "en", "severity": "Low"},
    {"text": "सरपंच साहब काम नहीं करा रहे हैं, बजट का हिसाब दिया जाए.", "expected": "Uncertain", "lang": "hi", "severity": "Low"},
    {"text": "General request for financial help for my son's marriage.", "expected": "Uncertain", "lang": "en", "severity": "Low"},
    {"text": "अतिक्रमण काढण्यासाठी अर्ज दिला होता, पुढे काहीच झाले नाही.", "expected": "Uncertain", "lang": "mr", "severity": "Medium"}
]

NAGPUR_TALUKAS = [
    "Nagpur Rural", "Hingna", "Kamptee", "Katol", "Narkhed",
    "Savner", "Kalameshwar", "Ramtek", "Mauda", "Parseoni",
    "Umred", "Kuhi", "Bhiwapur"
]

def generate_multilingual_dataset() -> pd.DataFrame:
    records = []
    record_id = 1
    
    # 1. Standard categorized records
    for category, lang_dict in COMPLAINT_TEMPLATES.items():
        for lang, items in lang_dict.items():
            for idx, (text, severity) in enumerate(items):
                taluka = NAGPUR_TALUKAS[(record_id - 1) % len(NAGPUR_TALUKAS)]
                records.append({
                    "id": record_id,
                    "text": text.strip(),
                    "category": category,
                    "language": lang,
                    "severity": severity,
                    "taluka": taluka,
                    "is_edge_case": False
                })
                record_id += 1
                
    # 2. Ambiguous edge cases for threshold evaluation
    for item in EDGE_CASE_COMPLAINTS:
        records.append({
            "id": record_id,
            "text": item["text"].strip(),
            "category": item["expected"],
            "language": item["lang"],
            "severity": item["severity"],
            "taluka": NAGPUR_TALUKAS[(record_id - 1) % len(NAGPUR_TALUKAS)],
            "is_edge_case": True
        })
        record_id += 1

    df = pd.DataFrame(records)
    return df

def save_datasets(df: pd.DataFrame):
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    raw_dir = os.path.join(base_dir, "datasets", "raw")
    processed_dir = os.path.join(base_dir, "datasets", "processed")
    os.makedirs(raw_dir, exist_ok=True)
    os.makedirs(processed_dir, exist_ok=True)
    
    # Save as JSON and CSV in raw and processed
    raw_json_path = os.path.join(raw_dir, "complaints_multilingual.json")
    processed_csv_path = os.path.join(processed_dir, "complaints_multilingual.csv")
    
    df.to_json(raw_json_path, orient="records", force_ascii=False, indent=2)
    df.to_csv(processed_csv_path, index=False, encoding="utf-8-sig")
    
    print(f"Generated {len(df)} complaint records.")
    print(f"Saved raw JSON: {raw_json_path}")
    print(f"Saved processed CSV: {processed_csv_path}")
    
    # Print class distribution
    print("\n--- Class Distribution (Excluding Edge Cases) ---")
    standard_df = df[~df["is_edge_case"]]
    print(standard_df["category"].value_counts())
    
    print("\n--- Language Distribution ---")
    print(standard_df["language"].value_counts())
    
    print("\n--- Severity Distribution ---")
    print(standard_df["severity"].value_counts())

if __name__ == "__main__":
    df = generate_multilingual_dataset()
    save_datasets(df)
