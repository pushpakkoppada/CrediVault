"""Fictional display-name pools keyed by Local Government Directory state code."""

from hashlib import sha256


# Pairs of given-name and family-name pools for synthetic accounts.
REGIONAL_NAMES = {
    1: ("Zoya Inaya Aamir Rehan Sana Danish Nida Adil", "Mir Dar Wani Bhat Shah Malik Lone Rather"),
    2: ("Anika Nisha Ritu Sakshi Kunal Mohit Nikhil Aman", "Thakur Rana Sharma Chauhan Negi Pathania Sood Verma"),
    3: ("Gurleen Harleen Jaspreet Navdeep Simran Arshdeep Harsimran Gagandeep", "Sandhu Gill Sidhu Brar Dhillon Grewal Bains Mann"),
    4: ("Gurleen Jaskirat Mehak Navneet Riya Aman Harnoor Karan", "Gill Bains Sethi Khanna Arora Anand Sood Sharma"),
    5: ("Isha Kavita Anjali Roshni Deepak Gaurav Pankaj Harish", "Rawat Bisht Negi Nautiyal Joshi Bhandari Panwar Kandari"),
    6: ("Anjali Neha Pooja Ritu Ajay Deepak Manish Sandeep", "Dahiya Malik Hooda Sangwan Dalal Ahlawat Yadav Saini"),
    7: ("Ishita Meera Alia Nisha Arjun Kabir Imran Karan", "Sethi Arora Khanna Chopra Qureshi Khan Anand Sharma"),
    8: ("Nandini Charvi Lavanya Rachna Harsh Lokesh Manav Yash", "Rathore Shekhawat Gehlot Choudhary Rajpurohit Bhandari Goyal Saini"),
    9: ("Ananya Priya Kritika Swati Aditya Abhishek Ankit Vivek", "Mishra Srivastava Tripathi Yadav Shukla Verma Saxena Pandey"),
    10: ("Anupama Richa Smita Priyanka Abhinav Aniket Anup Ravi", "Jha Sinha Prasad Thakur Yadav Mandal Kumar Verma"),
    11: ("Pema Tashi Dechen Sonam Anju Sarita Nima Anil", "Lepcha Bhutia Tamang Rai Gurung Limboo Subba Sherpa"),
    12: ("Tashi Nyima Yama Yapi Tana Tadar Gyatso Jampa", "Tsering Norbu Wangmu Nyorak Dai Tamuk Taku Namchoom"),
    13: ("Asen Moa Aliba Temjen Aren Tsali Atsu Nino", "Jamir Longkumer Aier Imsong Pongener Zeliang Lotha Sema"),
    14: ("Thoibi Sanatombi Chanu Bidya Ranjita Amarjit Dinesh Ratan", "Singh Devi Leima Chanu Laishram Ningthoujam Khumukcham Thounaojam"),
    15: ("Lalrinpuii Lalremruati Lalthanzami Vanlalhriati Lalremtluanga Vanlalruata Lalhmingmawia Zothansanga", "Ralte Sailo Chhangte Fanai Pachuau Hmar Khiangte Renthlei"),
    16: ("Anindita Mousumi Riya Sampa Abhijit Biswajit Dipankar Suman", "Deb Debbarma Tripura Jamatia Saha Das Dey Chakraborty"),
    17: ("Iba Wanmei Delina Rida Kitbok Pynshai Banri Bantei", "Khongwir Lyngdoh Nongrum Marbaniang Syiem Sangma Rynjah Mukhim"),
    18: ("Jonali Manashi Moumita Pranami Rituraj Anupam Bikash Dipankar", "Baruah Bora Saikia Gogoi Deka Hazarika Kalita Das"),
    19: ("Anindita Ishani Madhumita Sohini Abir Arindam Debjit Sayan", "Banerjee Basu Chatterjee Datta Ghosh Mukherjee Sen Roy"),
    20: ("Anima Rina Sunita Kanchan Birsa Deepak Manoj Prakash", "Tudu Soren Murmu Munda Toppo Kisku Mahto Sahu"),
    21: ("Ananya Ipsita Lipika Suchismita Debasis Pratyush Satyajit Subrat", "Dash Mohanty Mishra Nayak Panda Patnaik Sahoo Rout"),
    22: ("Anjana Chhaya Kirti Purnima Anuj Hemant Lokesh Umesh", "Sahu Verma Netam Markam Yadav Chandrakar Dewangan Kashyap"),
    23: ("Avani Nidhi Pallavi Rashi Aditya Aman Raghav Siddharth", "Tiwari Dubey Tomar Patel Verma Kushwaha Soni Chouhan"),
    24: ("Dhwani Hetal Jinal Kinjal Darshan Dhruv Harsh Mihir", "Patel Shah Desai Mehta Joshi Trivedi Dave Parmar"),
    27: ("Anagha Gauri Mrunal Sayali Amol Kedar Prasad Shreyas", "Deshmukh Jadhav Joshi Kulkarni Patil Pawar Shinde Kadam"),
    28: ("Akhila Harika Lahari Madhavi Tejaswini Bhargav Chaitanya Gopi Karthik Nikhil Sai Sravani", "Abburi Adusumilli Daggubati Gadde Galla Gunturu Kandukuri Kondapalli Nadella Nalluri Penumatsa Yarlagadda"),
    29: ("Anusha Deepa Kavya Spoorthi Vidya Chetan Darshan Manjunath Naveen Pradeep", "Acharya Bhat Desai Gowda Hegde Kulkarni Patil Rao Shetty Urs"),
    30: ("Anisha Andrea Isha Priya Arjun Neil Rahul Rohan", "D'Souza Fernandes Gomes Dias Naik Prabhu Kamat Dessai"),
    31: ("Afra Hiba Liyana Nida Adil Fayaz Irfan Shamil", "Abdulla Aboobacker Cheriyakoya Koya Manikfan Mohammed Muneer Nazeer"),
    32: ("Devika Gopika Meera Neha Anoop Arjun Sreeraj Vishnu", "Menon Nair Pillai Kurup Varghese Thomas Mathew Joseph"),
    33: ("Abinaya Dharani Janani Kayalvizhi Meenakshi Nivetha Aravind Gokul Kavin Pranav Surya Vignesh", "Arumugam Kannan Krishnan Murugan Natarajan Rajendran Raman Rajan Shanmugam Subramanian Thangavel Velu"),
    34: ("Amudha Anjana Divya Kalai Revathi Arjun Aravind Kavin Naveen Velan", "Arumugam Kannan Krishnan Murugan Natarajan Rajendran Raman Shanmugam Subramanian Velu"),
    35: ("Ananya Archana Diya Farah Ayaan Pranav Rohan Sayan", "Das Dutta Mondal Nair Paul Rahman Roy Saha"),
    36: ("Akshara Bhavana Mounika Sravya Srivalli Rahul Rakesh Sai Kiran Varun Vamshi Harish", "Akunuri Anumula Bandi Chintala Dandamudi Goud Jupally Kallem Konda Marri Naini Palle"),
    37: ("Dolma Dechen Lhamo Rinchen Tashi Stanzin Jigmet Kunzang", "Angmo Chosdol Dolkar Dorjay Gyatso Namgyal Norbu Wangchuk"),
    38: ("Avani Bhakti Dhara Hiral Darsh Dev Harsh Jay", "Patel Desai Parmar Rathod Shah Naik Solanki Tandel"),
}


def regional_name(state: int, district: int, subdistrict: int, email: str) -> str:
    given, family = (pool.split() for pool in REGIONAL_NAMES[state])
    # Email distinguishes accounts sharing a locality. The hash keeps names stable across runs.
    digest = sha256(f"{state}:{district}:{subdistrict}:{email}".encode()).digest()
    given_index = int.from_bytes(digest[:4], "big") % len(given)
    family_index = int.from_bytes(digest[4:8], "big") % len(family)
    return f"{given[given_index]} {family[family_index]}"
