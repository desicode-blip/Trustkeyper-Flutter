/// Cities and their known areas, for the address form: the city is picked
/// first, then the area box suggests areas of that city only. A city that is
/// not here can still be typed; its areas are typed by hand.
library;

/// Hyderabad areas (from the Rental Desk list, plus more).
const tk2Areas = [
  'Gachibowli',
  'Kondapur',
  'Madhapur',
  'Hitech City',
  'Financial District',
  'Nanakramguda',
  'Kokapet',
  'Narsingi',
  'Puppalaguda',
  'Manikonda',
  'Nallagandla',
  'Tellapur',
  'Kollur',
  'Gopanpally',
  'Lingampally',
  'Chandanagar',
  'Miyapur',
  'Bachupally',
  'Nizampet',
  'Kukatpally',
  'KPHB',
  'Jubilee Hills',
  'Banjara Hills',
  'Film Nagar',
  'Raidurg',
  'Khajaguda',
  'Shaikpet',
  'Tolichowki',
  'Mehdipatnam',
  'Attapur',
  'Begumpet',
  'Ameerpet',
  'Somajiguda',
  'Secunderabad',
  'Kompally',
  'Uppal',
  'LB Nagar',
  'Kothapet',
  'Dilsukhnagar',
  'Gandipet',
  'Osman Nagar',
  'Serilingampally',
  'Hafeezpet',
  'Hydernagar',
  'Pragathi Nagar',
  'Moosapet',
  'Erragadda',
  'SR Nagar',
  'Panjagutta',
  'Mokila',
  'Shamshabad',
  'Adibatla',
  'Pocharam',
  'Kokapet Neopolis',
  'Mindspace',
  'Alkapur Township',
  'Bowenpally',
  'Kapra',
  'Sainikpuri',
  'Malkajgiri',
  'Habsiguda',
  'Tarnaka',
  'Nagole',
  'Madinaguda',
  'Ameenpur',
  'Beeramguda',
  'Patancheru',
  'Shamirpet',
  'Medchal',
  'Kismatpur',
  'Bandlaguda Jagir',
  'Rajendranagar',
  'Manchirevula',
  'Gowlidoddi',
  'Masjid Banda',
  'Botanical Garden',
  'Kavuri Hills',
  'Ayyappa Society',
  'Jubilee Enclave',
  'Whitefields',
  'Sriram Nagar',
  'Vittal Rao Nagar',
  'Kothaguda',
  'Madhura Nagar',
  'Yousufguda',
  'Borabanda',
  'Sanath Nagar',
  'Balanagar',
  'Jeedimetla',
  'Suchitra',
  'Alwal',
  'Trimulgherry',
  'Marredpally',
  'Himayatnagar',
  'Abids',
  'Nampally',
  'Lakdikapul',
  'Khairatabad',
  'Narayanguda',
  'Kachiguda',
  'Malakpet',
  'Saroornagar',
  'Vanasthalipuram',
  'Hayathnagar',
  'Boduppal',
  'Peerzadiguda',
  'Ghatkesar',
  'ECIL',
  'AS Rao Nagar',
  'Neredmet',
  'Yapral',
];

/// City to (other names people type, areas). Order = order of the picker.
const _cities = <String, (List<String>, List<String>)>{
  'Hyderabad': (['cyberabad', 'secunderabad'], tk2Areas),
  'Bengaluru': (['bangalore', 'bengalooru'], [
    'Koramangala', 'Indiranagar', 'HSR Layout', 'BTM Layout', 'Whitefield', 'Marathahalli', 'Bellandur', 'Sarjapur',
    'Sarjapur Road', 'Electronic City', 'Haralur', 'Kasavanahalli', 'Kadubeesanahalli', 'Varthur', 'Panathur', 'Brookefield',
    'Kundalahalli', 'Mahadevapura', 'KR Puram', 'Hoodi', 'ITPL', 'Hebbal', 'Yelahanka', 'Thanisandra',
    'Hennur', 'Manyata Tech Park', 'Nagavara', 'Kalyan Nagar', 'HRBR Layout', 'Kammanahalli', 'Banaswadi', 'RT Nagar',
    'Sahakara Nagar', 'Jakkur', 'Devanahalli', 'Bagalur', 'Malleshwaram', 'Rajajinagar', 'Yeshwanthpur', 'Vijayanagar',
    'Basavanagudi', 'Jayanagar', 'JP Nagar', 'Banashankari', 'Bannerghatta Road', 'Arekere', 'Hulimavu', 'Begur',
    'Bommanahalli', 'Kudlu Gate', 'Singasandra', 'Hosa Road', 'Chandapura', 'Anekal', 'Attibele', 'Domlur',
    'Ulsoor', 'Frazer Town', 'Cooke Town', 'Cox Town', 'Richmond Town', 'Shanthinagar', 'Shivajinagar', 'MG Road',
    'Old Airport Road', 'Murugeshpalya', 'CV Raman Nagar', 'Kaggadasapura', 'Budigere Cross', 'Hoskote', 'Kengeri', 'Rajarajeshwari Nagar',
    'Nagarbhavi', 'Uttarahalli', 'Kanakapura Road', 'Konanakunte', 'Peenya', 'Jalahalli', 'Vidyaranyapura', 'Mathikere',
    'Sadashivanagar', 'Wilson Garden', 'Ejipura', 'Carmelaram', 'Gunjur', 'Dommasandra',
  ]),
  'Mumbai': (['bombay'], [
    'Andheri East', 'Andheri West', 'Bandra East', 'Bandra West', 'Bandra Kurla Complex', 'Borivali East', 'Borivali West', 'Kandivali East',
    'Kandivali West', 'Malad East', 'Malad West', 'Goregaon East', 'Goregaon West', 'Jogeshwari', 'Juhu', 'Versova',
    'Lokhandwala', 'Santacruz East', 'Santacruz West', 'Khar', 'Vile Parle', 'Powai', 'Chandivali', 'Saki Naka',
    'Ghatkopar East', 'Ghatkopar West', 'Vikhroli', 'Kanjurmarg', 'Bhandup', 'Mulund East', 'Mulund West', 'Chembur',
    'Kurla', 'Sion', 'Wadala', 'Dadar', 'Matunga', 'Mahim', 'Prabhadevi', 'Worli',
    'Lower Parel', 'Parel', 'Byculla', 'Mahalaxmi', 'Tardeo', 'Malabar Hill', 'Cuffe Parade', 'Colaba',
    'Marine Lines', 'Dahisar', 'Mira Road', 'Bhayandar', 'Govandi', 'Mankhurd', 'Sewri',
  ]),
  'Navi Mumbai': (['new mumbai'], [
    'Vashi', 'Nerul', 'Belapur', 'CBD Belapur', 'Kharghar', 'Panvel', 'New Panvel', 'Airoli',
    'Ghansoli', 'Kopar Khairane', 'Sanpada', 'Juinagar', 'Seawoods', 'Ulwe', 'Kamothe', 'Kalamboli',
    'Taloja', 'Turbhe', 'Rabale', 'Palm Beach Road',
  ]),
  'Thane': ([], [
    'Ghodbunder Road', 'Majiwada', 'Manpada', 'Kolshet Road', 'Hiranandani Estate', 'Kasarvadavali', 'Vartak Nagar', 'Naupada',
    'Panchpakhadi', 'Wagle Estate', 'Kopri', 'Waghbil', 'Anand Nagar', 'Balkum', 'Kalwa', 'Pokhran Road',
    'Dombivli', 'Kalyan',
  ]),
  'Pune': (['poona'], [
    'Hinjewadi', 'Wakad', 'Baner', 'Balewadi', 'Aundh', 'Pashan', 'Bavdhan', 'Kothrud',
    'Karve Nagar', 'Warje', 'Sinhagad Road', 'Shivajinagar', 'Deccan Gymkhana', 'Koregaon Park', 'Kalyani Nagar', 'Viman Nagar',
    'Kharadi', 'Wagholi', 'Magarpatta', 'Hadapsar', 'Mundhwa', 'Fursungi', 'Undri', 'NIBM Road',
    'Kondhwa', 'Wanowrie', 'Camp', 'Swargate', 'Bibwewadi', 'Katraj', 'Ambegaon', 'Dhanori',
    'Lohegaon', 'Vishrantwadi', 'Yerawada', 'Pimpri', 'Chinchwad', 'Pimple Saudagar', 'Pimple Nilakh', 'Pimple Gurav',
    'Ravet', 'Punawale', 'Tathawade', 'Nigdi', 'Akurdi', 'Moshi', 'Bhosari', 'Chakan',
    'Talegaon', 'Manjri', 'Keshav Nagar', 'Sus', 'Mahalunge',
  ]),
  'Chennai': (['madras'], [
    'Adyar', 'Anna Nagar', 'T Nagar', 'Velachery', 'Sholinganallur', 'Thoraipakkam', 'Perungudi', 'OMR',
    'Navalur', 'Siruseri', 'Kelambakkam', 'Medavakkam', 'Pallikaranai', 'Tambaram', 'Chromepet', 'Pallavaram',
    'Guindy', 'Saidapet', 'Nungambakkam', 'Mylapore', 'Alwarpet', 'Besant Nagar', 'Thiruvanmiyur', 'ECR',
    'Neelankarai', 'Injambakkam', 'Porur', 'Valasaravakkam', 'Vadapalani', 'KK Nagar', 'Ashok Nagar', 'West Mambalam',
    'Kodambakkam', 'Virugambakkam', 'Mogappair', 'Ambattur', 'Avadi', 'Poonamallee', 'Koyambedu', 'Kilpauk',
    'Egmore', 'Perambur', 'Kolathur', 'Madhavaram', 'Manapakkam', 'Nandambakkam', 'Royapettah', 'Padur',
    'Perumbakkam', 'Karapakkam', 'Madipakkam', 'Nanganallur', 'Adambakkam', 'Iyyappanthangal',
  ]),
  'Delhi': (['new delhi', 'delhi ncr'], [
    'Dwarka', 'Rohini', 'Saket', 'Vasant Kunj', 'Vasant Vihar', 'Hauz Khas', 'Green Park', 'Greater Kailash',
    'Defence Colony', 'Lajpat Nagar', 'South Extension', 'Malviya Nagar', 'Chittaranjan Park', 'Kalkaji', 'Nehru Place', 'New Friends Colony',
    'Jangpura', 'Nizamuddin', 'Karol Bagh', 'Rajouri Garden', 'Janakpuri', 'Punjabi Bagh', 'Paschim Vihar', 'Pitampura',
    'Shalimar Bagh', 'Model Town', 'Mukherjee Nagar', 'Civil Lines', 'Mayur Vihar', 'Preet Vihar', 'Laxmi Nagar', 'Patparganj',
    'Connaught Place', 'Chanakyapuri', 'RK Puram', 'Munirka', 'Chattarpur', 'Mehrauli', 'Uttam Nagar', 'Patel Nagar',
    'Tilak Nagar', 'Ashok Vihar', 'Okhla', 'Sarita Vihar', 'Jasola', 'Safdarjung Enclave', 'SDA', 'Panchsheel Park',
  ]),
  'Gurugram': (['gurgaon'], [
    'DLF Phase 1', 'DLF Phase 2', 'DLF Phase 3', 'DLF Phase 4', 'DLF Phase 5', 'Golf Course Road', 'Golf Course Extension Road', 'Sohna Road',
    'MG Road', 'Cyber City', 'Udyog Vihar', 'Sushant Lok', 'South City 1', 'South City 2', 'Nirvana Country', 'Palam Vihar',
    'Dwarka Expressway', 'New Gurgaon', 'Manesar', 'Sector 14', 'Sector 22', 'Sector 23', 'Sector 31', 'Sector 43',
    'Sector 45', 'Sector 46', 'Sector 47', 'Sector 48', 'Sector 49', 'Sector 50', 'Sector 54', 'Sector 56',
    'Sector 57', 'Sector 65', 'Sector 67', 'Sector 70', 'Sector 82', 'Sector 102',
  ]),
  'Noida': ([], [
    'Sector 15', 'Sector 16', 'Sector 18', 'Sector 25', 'Sector 29', 'Sector 37', 'Sector 44', 'Sector 45',
    'Sector 50', 'Sector 51', 'Sector 52', 'Sector 61', 'Sector 62', 'Sector 74', 'Sector 75', 'Sector 76',
    'Sector 77', 'Sector 78', 'Sector 79', 'Sector 93', 'Sector 100', 'Sector 104', 'Sector 107', 'Sector 110',
    'Sector 120', 'Sector 121', 'Sector 128', 'Sector 134', 'Sector 137', 'Sector 143', 'Sector 150', 'Noida Extension',
    'Film City',
  ]),
  'Greater Noida': ([], [
    'Alpha 1', 'Alpha 2', 'Beta 1', 'Beta 2', 'Gamma 1', 'Gamma 2', 'Delta 1', 'Omega 1',
    'Chi 4', 'Phi 1', 'Pari Chowk', 'Knowledge Park', 'Techzone 4', 'Greater Noida West', 'Yamuna Expressway', 'Swarn Nagri',
  ]),
  'Ghaziabad': ([], [
    'Indirapuram', 'Vaishali', 'Vasundhara', 'Kaushambi', 'Raj Nagar Extension', 'Raj Nagar', 'Crossings Republik', 'Kavi Nagar',
    'Sahibabad', 'Shalimar Garden', 'Govindpuram', 'Siddharth Vihar',
  ]),
  'Kolkata': (['calcutta'], [
    'Salt Lake', 'New Town', 'Rajarhat', 'Ballygunge', 'Alipore', 'Behala', 'Tollygunge', 'Jadavpur',
    'Garia', 'Kasba', 'Gariahat', 'Park Street', 'Dum Dum', 'Lake Town', 'Ultadanga', 'Kankurgachi',
    'Phool Bagan', 'EM Bypass', 'Ruby', 'Mukundapur', 'Santoshpur', 'Jodhpur Park', 'Lake Gardens', 'New Alipore',
    'Bhowanipore', 'Baguiati', 'Kestopur', 'Howrah', 'Shibpur', 'Barasat', 'Madhyamgram', 'Joka',
    'Narendrapur', 'Sonarpur', 'Topsia', 'Tangra', 'Beliaghata', 'Shyambazar',
  ]),
  'Ahmedabad': (['amdavad'], [
    'Satellite', 'Bodakdev', 'Vastrapur', 'Prahlad Nagar', 'Thaltej', 'SG Highway', 'Bopal', 'South Bopal',
    'Gota', 'Chandkheda', 'Motera', 'Navrangpura', 'Ambawadi', 'Paldi', 'Maninagar', 'Naranpura',
    'Ghatlodia', 'Memnagar', 'Gurukul', 'Science City', 'Sola', 'Shela', 'Ranip', 'Nikol',
    'Vastral', 'Naroda', 'Sabarmati', 'Jodhpur', 'Makarba', 'Sarkhej', 'Gandhinagar',
  ]),
  'Visakhapatnam': (['vizag', 'vishakhapatnam'], [
    'MVP Colony', 'Madhurawada', 'Gajuwaka', 'Dwaraka Nagar', 'Seethammadhara', 'Rushikonda', 'Yendada', 'Siripuram',
    'Beach Road', 'Lawsons Bay Colony', 'PM Palem', 'Kommadi', 'Pendurthi', 'NAD Junction', 'Akkayyapalem', 'Gopalapatnam',
    'Murali Nagar', 'Sheela Nagar', 'Kurmannapalem', 'Simhachalam',
  ]),
  'Vijayawada': (['bezawada'], [
    'Benz Circle', 'Labbipet', 'Moghalrajpuram', 'Governorpet', 'Patamata', 'Gunadala', 'Bhavanipuram', 'Poranki',
    'Penamaluru', 'Kanuru', 'Gollapudi', 'Satyanarayanapuram', 'Auto Nagar', 'Ajit Singh Nagar', 'Tadepalli', 'Mangalagiri',
    'Gannavaram', 'Ramavarappadu', 'Nidamanuru', 'Enikepadu',
  ]),
  'Kochi': (['cochin', 'ernakulam'], [
    'Kakkanad', 'Edappally', 'Kaloor', 'Palarivattom', 'Vyttila', 'Kadavanthra', 'Panampilly Nagar', 'Marine Drive',
    'Fort Kochi', 'Thrippunithura', 'Aluva', 'Kalamassery', 'Vennala', 'Thevara', 'Elamakkara', 'Maradu',
    'Infopark', 'Angamaly', 'Mattancherry', 'Ravipuram',
  ]),
  'Coimbatore': (['kovai'], [
    'RS Puram', 'Gandhipuram', 'Peelamedu', 'Saibaba Colony', 'Saravanampatti', 'Race Course', 'Singanallur', 'Ganapathy',
    'Vadavalli', 'Ramanathapuram', 'Kovaipudur', 'Kalapatti', 'Ondipudur', 'Thudiyalur', 'Sulur', 'Avinashi Road',
    'Podanur', 'Ukkadam',
  ]),
  'Jaipur': ([], [
    'Malviya Nagar', 'Vaishali Nagar', 'Mansarovar', 'Jagatpura', 'C Scheme', 'Raja Park', 'Tonk Road', 'Ajmer Road',
    'Bani Park', 'Jhotwara', 'Sodala', 'Pratap Nagar', 'Sanganer', 'Sitapura', 'Civil Lines', 'Tilak Nagar',
    'Gopalpura', 'Vidhyadhar Nagar', 'Durgapura', 'Patrakar Colony',
  ]),
  'Chandigarh': (['tricity'], [
    'Sector 7', 'Sector 8', 'Sector 9', 'Sector 15', 'Sector 16', 'Sector 20', 'Sector 21', 'Sector 22',
    'Sector 33', 'Sector 34', 'Sector 35', 'Sector 36', 'Sector 37', 'Sector 38', 'Sector 40', 'Sector 44',
    'Sector 45', 'Manimajra', 'IT Park', 'Zirakpur', 'Mohali', 'Panchkula', 'Kharar',
  ]),
  'Lucknow': ([], [
    'Gomti Nagar', 'Gomti Nagar Extension', 'Hazratganj', 'Aliganj', 'Indira Nagar', 'Mahanagar', 'Jankipuram', 'Alambagh',
    'Ashiyana', 'Vikas Nagar', 'Rajajipuram', 'Chinhat', 'Faizabad Road', 'Sushant Golf City', 'Vrindavan Yojana', 'Aminabad',
    'Nirala Nagar',
  ]),
  'Indore': ([], [
    'Vijay Nagar', 'Palasia', 'Bhawarkua', 'Nipania', 'Scheme 54', 'Scheme 78', 'Scheme 140', 'Rau',
    'Bicholi Mardana', 'Super Corridor', 'Rajendra Nagar', 'Annapurna', 'Sudama Nagar', 'Saket Nagar', 'Mahalaxmi Nagar', 'AB Road',
    'Bengali Square',
  ]),
};

/// Cities for the picker.
List<String> get cityNames => _cities.keys.toList();

/// The listed name of a typed city ("bangalore" is Bengaluru), else as typed.
String cityNamed(String typed) {
  final q = typed.trim().toLowerCase();
  for (final e in _cities.entries) {
    if (e.key.toLowerCase() == q || e.value.$1.contains(q)) return e.key;
  }
  return typed.trim();
}

/// Cities matching what is typed in the picker, by either name.
List<String> citiesMatching(String typed) {
  final q = typed.trim().toLowerCase();
  return [
    for (final e in _cities.entries)
      if (e.key.toLowerCase().contains(q) || e.value.$1.any((n) => n.contains(q))) e.key,
  ];
}

/// Known areas of a city; empty for a city that is not listed.
List<String> areasOf(String city) => _cities[cityNamed(city)]?.$2 ?? const [];
