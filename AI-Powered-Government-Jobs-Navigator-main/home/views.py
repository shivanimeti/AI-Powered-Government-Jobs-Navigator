from django.shortcuts import render
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
import os
import csv
import json
import pandas as pd
from .chatbot import get_gemini_response
from .scrape import scrape_and_save
from django.db.models import Count
from django.db.models.functions import TruncDate
from users.models import ChatHistory
from .models import WishlistItem
from datetime import datetime

def first(request):
    """
    Render the first page with a welcome message.
    """
    return render(request, 'index.html')

def index(request):
    """
    Render the home page with job data scraped from the target website.
    """
    # Scrape and save the latest data to CSV (if not already present or always refresh)
    csv_file = os.path.join(os.path.dirname(__file__), "freejobalert_latest_notifications.csv")
    if not os.path.exists(csv_file):
        jobs = scrape_and_save(csv_file)
    else:
        jobs = []
        with open(csv_file, encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                jobs.append(row)

    # Extract unique qualifications from actual job data
    all_qualifications = set()
    for job in jobs:
        qual = job.get("Qualification", "")
        if qual and qual.strip():
            # Split by comma and clean each qualification
            quals = [q.strip() for q in qual.split(",")]
            all_qualifications.update(quals)
    
    # Add common qualifications that might not be in current data
    additional_quals = [
        "5th", "6th", "7th", "8th", "9th", "10TH", "12TH", "ITI", "Diploma", "Certificate Course",
        "Any Graduate", "Any Post Graduate", "Any Masters Degree", "Any Bachelors Degree",
        "B.A", "B.Sc", "B.Com", "B.Tech/B.E", "BBA", "BCA", "B.Ed", "B.Pharm", "BDS", "MBBS", "BAMS", "BHMS", "BUMS",
        "M.A", "M.Sc", "M.Com", "M.E/M.Tech", "MBA/PGDM", "MCA", "M.Ed", "M.Pharm", "MD", "MS", "MS/MD",
        "M.Phil/Ph.D", "Ph.D", "Doctorate", "CA", "CS", "ICWA", "ICSI", "LLB", "LLM",
        "DMLT", "MLT", "GNM", "ANM", "DNB", "M.Ch", "DM", "PG Diploma", "PGDBM", "PGDM",
        "BPT", "MPT", "BSW", "MSW", "BVSC", "MVSC", "BMLT", "BPEd", "MOT", "MPT",
        "Retired Staff", "Other"
    ]
    
    # Combine and sort qualifications
    qualifications = sorted(list(all_qualifications.union(set(additional_quals))))

    # Extract unique companies from the "Recruitment Board" column
    companies = sorted({job.get("Recruitment Board", "").strip() for job in jobs if job.get("Recruitment Board", "").strip()})
    
    # Define company categories based on organization types
    company_categories = {
        "Banking & Financial": [
            "RBI", "SBI", "Bank of Baroda", "Bank of Maharashtra", "Federal Bank", "UCO Bank", 
            "Punjab and Sind Bank", "City Union Bank", "Nainital Bank", "JDCC Bank", "JK Bank",
            "NABARD", "NABFINS", "IPPB", "SIDBI SVCL", "TSCAB"
        ],
        "IITs & Engineering": [
            "IIT Delhi", "IIT Bombay", "IIT Madras", "IIT Kanpur", "IIT Kharagpur", "IIT Roorkee",
            "IIT Guwahati", "IIT Hyderabad", "IIT Gandhinagar", "IIT Indore", "IIT Patna", "IIT BHU",
            "IIT Bhilai", "IIT Dharwad", "IIT Jammu", "IIT ISM Dhanbad", "NIT Calicut", "NIT Goa",
            "NIT Kurukshetra", "NIT Meghalaya", "NIT Patna", "NIT Rourkela", "NIT Warangal",
            "MANIT Bhopal", "MNNIT Allahabad", "SVNIT", "IIIT Allahabad", "IIIT Bhopal", "IIIT Pune",
            "IIIT Sonepat", "IIIT Surat", "IIITM Gwalior", "IIITM Kerala"
        ],
        "Medical & Healthcare": [
            "AIIMS Delhi", "AIIMS Bhopal", "AIIMS Bhubaneswar", "AIIMS Gorakhpur", "AIIMS Guwahati",
            "AIIMS Jammu", "AIIMS Jodhpur", "AIIMS Madurai", "AIIMS Mangalagiri", "AIIMS Nagpur",
            "AIIMS Raipur", "AIIMS Rajkot", "AIIMS Rishikesh", "AIIMS Bathinda", "JIPMER", "PGIMER",
            "SGPGIMS", "SGPGIMS Lucknow", "TMC", "Tata Memorial Hospital", "CMC Vellore", "SCTIMST",
            "NEIGRIHMS", "NIMHANS", "NIPER", "NIPER Raebareli", "ACTREC", "GIPMER", "GMCH Chandigarh",
            "GMCH Tiruppur", "HBCH MPMMCC", "HBCHRC", "IGMCRI", "VMMC Safdarjung Hospital"
        ],
        "Central Government": [
            "DRDO", "ISRO SAC", "ISRO SDSC SHAR", "BHEL", "BEL", "HAL", "ONGC", "IOCL", "GAIL",
            "NTPC", "POWERGRID", "SAIL", "NMDC", "NPCIL", "NEEPCO", "MOIL", "OPGC", "Oil India",
            "CIL", "SECL", "NCL", "HUDCO", "CONCOR", "RITES", "RVNL", "NCRTC", "DMRC", "MAHA Metro",
            "Railway NER", "Northern Railway", "Southern Railway", "SWR", "RRB", "RRB NTPC",
            "RRC NCR", "RRC NER", "RRC NWR", "RRC South Central Railway", "Indian Army", "BSF",
            "CRPF", "Indian Coast Guard", "Intelligence Bureau", "NIA", "SFIO", "Territorial Army"
        ],
        "Universities & Education": [
            "Delhi University", "JNU", "BHU", "Calicut University", "Anna University", "Panjab University",
            "Gujarat University", "Goa University", "Kurukshetra University", "Jadavpur University",
            "Presidency University", "Visva Bharati", "Tripura University", "Nagaland University",
            "Ambedkar University Delhi", "Amrita Vishwa Vidyapeetham", "BITS Pilani", "IISc Bangalore",
            "IISER Bhopal", "IISER Pune", "IISER Thiruvananthapuram", "IISER Tirupati", "NISER Bhubaneswar",
            "TIFR", "TISS", "IIEST Shibpur", "IISWBM", "SNU", "Integral University", "J.C. Bose University"
        ],
        "State Government": [
            "TNPSC", "MPPSC", "UPPSC", "WBPSC", "GPSSB", "GSSSB", "JKSSB", "JSSC", "BSSC", "BTSC",
            "CGPSC", "Arunachal Pradesh PSC", "Meghalaya PSC", "Mizoram PSC", "Tripura PSC", "RPSC",
            "APPSC", "APSC", "MPESB", "WBSSC", "TNMRB", "TNTRB", "TSLPRB", "WBHRB", "WBMSC",
            "DSSSB", "MP Police", "Nagaland Police", "Jharkhand Home Guard", "Maharashtra Sainik Welfare"
        ],
        "Research & Development": [
            "CSIR NCL", "CSIR NGRI", "CSIR NIO", "CSIR NIScPR", "CSIR NML", "CSIR CSMCRI", "CSIR IICT",
            "CSIR IIIM", "ICAR IARI", "ICAR IIPR", "ICAR NBPGR", "ICAR NBSSLUP", "ICAR NIPB",
            "ICMR", "ICMR NIMR", "ICMR NIRTH", "ICMR RMRCBB", "BIRAC", "NBRC", "NCBS", "SNBNCBS",
            "NII", "NIAB", "NIELIT Calicut", "NIEPID", "NIEPMD", "NIRDPR", "NITTTR Kolkata",
            "DRDE DRDO", "DRDO DYSLQT", "DRDO ITM", "DRDO ITR", "LRDE DRDO", "ITR DRDO", "CASDIC DRDO"
        ],
        "Public Sector Undertakings": [
            "BHEL", "BEL", "HAL", "ONGC", "IOCL", "GAIL", "NTPC", "POWERGRID", "SAIL", "NMDC",
            "NPCIL", "NEEPCO", "MOIL", "OPGC", "Oil India", "CIL", "SECL", "NCL", "HUDCO", "CONCOR",
            "RITES", "RVNL", "NCRTC", "DMRC", "MAHA Metro", "Railway NER", "Northern Railway",
            "Southern Railway", "SWR", "RRB", "RRB NTPC", "RRC NCR", "RRC NER", "RRC NWR",
            "RRC South Central Railway", "Indian Army", "BSF", "CRPF", "Indian Coast Guard",
            "Intelligence Bureau", "NIA", "SFIO", "Territorial Army"
        ],
        "Regulatory Bodies": [
            "SEBI", "CERC", "CERSAI", "PNGRB", "SFIO", "NIA", "Intelligence Bureau", "RBI",
            "NABARD", "SIDBI SVCL", "TSCAB", "IPPB", "NABFINS", "Bank of Baroda", "Bank of Maharashtra",
            "Federal Bank", "UCO Bank", "Punjab and Sind Bank", "City Union Bank", "Nainital Bank",
            "JDCC Bank", "JK Bank", "SBI"
        ],
        "Municipal Corporations": [
            "Delhi Municipal Corporation", "Kolkata Municipal Corporation", "Mumbai Port Authority",
            "Chennai Port Authority", "Cochin Port Authority", "Surat Municipal Corporation",
            "Thane Municipal Corporation", "Bathinda Municipal Corporation", "Bhavnagar Municipal Corporation",
            "NMMC", "MPT Goa", "Mumbai Customs Zone", "Regional Passport Office Pune"
        ]
    }
    
    # Define state-wise categories
    state_categories = {
        "Andhra Pradesh": [
            "APEDA", "APCRDA", "APSRTC", "APMIP Vizianagaram", "APPSC", "APSC", "ANGRAU", "Dr YSR Horticultural University",
            "TNAU", "TNMRB", "TNTRB", "TNPSC", "TNHRCE", "TNPDCL", "TNRD", "TNRD Nagapattinam", "TSCAB", "TSECL", "TSLPRB"
        ],
        "Arunachal Pradesh": [
            "Arunachal Pradesh PSC"
        ],
        "Assam": [
            "IIT Guwahati", "MHRB Assam", "AIIMS Guwahati", "Gauhati High Court", "Kamrup Metro District Court"
        ],
        "Bihar": [
            "Bihar Police CID", "IIT Patna", "NIT Patna", "ICDS Bihar", "WCDC Bihar", "Bihar CSBC", "Bihar Museum"
        ],
        "Chhattisgarh": [
            "IIT Bhilai", "Chhattisgarh Forest Department", "AIIMS Raipur", "Chhattisgarh High Court", "WCD Chhattisgarh"
        ],
        "Delhi": [
            "IIT Delhi", "AIIMS Delhi", "Delhi Municipal Corporation", "DSSSB", "DMRC", "Delhi University", "Ambedkar University Delhi"
        ],
        "Goa": [
            "NIT Goa", "Goa Samagra Shiksha", "RARIMMMR Goa", "Goa Labour Welfare Board", "Goa SRLM", "Goa University", "MPT Goa"
        ],
        "Gujarat": [
            "IIT Gandhinagar", "Samagra Shiksha Gujarat", "Gujarat University", "GSSSB", "GPSSB", "GSCERT", "GSTAT"
        ],
        "Haryana": [
            "GMCH Chandigarh", "ESIC Faridabad", "NHM Haryana", "Haryana Power Utilities", "ULB Haryana"
        ],
        "Himachal Pradesh": [
            "CSKHPKV", "ECHS Kinnaur"
        ],
        "Jharkhand": [
            "IIM Ranchi", "Jharkhand Home Guard"
        ],
        "Karnataka": [
            "IISc Bangalore", "IIM Bangalore", "Kalyana Karnataka KEA", "K-DISC", "KAU", "KEA", "KFON", "KINFRA", "KSP", "KSSSCI", "KUFOS"
        ],
        "Kerala": [
            "NAM Kerala", "IISER Thiruvananthapuram", "IIITM Kerala", "NIELIT Calicut", "University of Calicut", "KGMU", "KHPT", "KVK Pal"
        ],
        "Madhya Pradesh": [
            "AIIMS Bhopal", "IISER Bhopal", "MANIT Bhopal", "MPPSC", "MPESB", "MPERC", "MPPGCL", "MP Police", "HBCH MPMMCC", "HBCHRC", "HBCSE", "HCL", "HMFW AP"
        ],
        "Maharashtra": [
            "ARI Pune", "IISER Pune", "AIIMS Nagpur", "TMC", "Tata Memorial Hospital", "Maharashtra Sainik Welfare Department", "Mumbai Port Authority", "Mumbai Customs Zone", "Thane Municipal Corporation", "Surat Municipal Corporation", "MAHA Metro"
        ],
        "Meghalaya": [
            "NIT Meghalaya", "Meghalaya PSC"
        ],
        "Mizoram": [
            "Mizoram PSC"
        ],
        "Nagaland": [
            "Nagaland University", "Nagaland Police"
        ],
        "Odisha": [
            "WCD Odisha", "AIIMS Bhubaneswar", "NISER Bhubaneswar", "OAV", "OAV Ganjam", "Puri District", "Gariaband District", "Mahasamund District", "Zilla Swasthya Samiti Gajapati", "Zilla Swasthya Samiti Ganjam"
        ],
        "Punjab": [
            "GMCH Chandigarh", "Punjab and Sind Bank", "Ludhiana Urban Water and Wastewater Management", "PAU", "Punjab University", "UHSR Rohtak"
        ],
        "Rajasthan": [
            "AIIMS Jodhpur", "IIM Udaipur", "Agriculture University Jodhpur", "RPSC", "RRC NWR", "RRU", "RSSB", "Rashtriya Military School Ajmer"
        ],
        "Tamil Nadu": [
            "IIT Madras", "NIT Calicut", "TNPSC", "TNMRB", "TNTRB", "TNHRCE", "TNPDCL", "TNRD", "TNRD Nagapattinam", "Anna University", "DCPU Chennai", "DCPU Madurai", "DCPU Simdega", "DSWO Chennai", "DSWO Vellore", "Madurai Revenue Department", "Karur Revenue Department", "Tirunelveli Revenue Department", "Salem District", "Thoothukudi District Court"
        ],
        "Telangana": [
            "BTSC", "TSCAB", "TSECL", "TSLPRB", "JIPMER", "CITD Hyderabad", "PJTSAU", "OUAT", "Satavahana University", "Shivaji University"
        ],
        "Tripura": [
            "Tripura PSC", "Tripura University"
        ],
        "Uttar Pradesh": [
            "IIT Kanpur", "IIT Roorkee", "IIIT Allahabad", "MNNIT Allahabad", "UPPSC", "UPPCL", "UPPSC", "UUHF", "KGMU", "Lucknow", "Kanpur", "Agra", "Varanasi", "IIM Lucknow", "IIM Kashipur", "IIM Jammu", "IIM Nagpur", "IIM Udaipur", "IIM Ranchi", "IIM Ahmedabad", "IIM Bangalore", "IIM Kozhikode", "IIM Jammu", "IIM Kashipur", "IIM Lucknow", "IIM Nagpur", "IIM Ranchi", "IIM Udaipur"
        ],
        "Uttarakhand": [
            "IIT Roorkee", "GBPUAT", "UAS Dharwad", "RLBCAU", "RGNAU", "RGSSH", "RGIPT", "RINL", "RITES", "RVNL", "Railway NER", "Northern Railway", "Southern Railway", "SWR", "RRB", "RRB NTPC", "RRC NCR", "RRC NER", "RRC NWR", "RRC South Central Railway", "Indian Army", "BSF", "CRPF", "Indian Coast Guard", "Intelligence Bureau", "NIA", "SFIO", "Territorial Army"
        ],
        "West Bengal": [
            "NITTTR Kolkata", "SMP Kolkata", "Kolkata Municipal Corporation", "WBPSC", "WBSSC", "WBHRB", "WBMSC", "WCD Odisha", "WCD Puducherry", "WII", "Jadavpur University", "Presidency University", "Visva Bharati", "Tripura University", "Nagaland University", "Ambedkar University Delhi", "Amrita Vishwa Vidyapeetham", "BITS Pilani", "IISc Bangalore", "IISER Bhopal", "IISER Pune", "IISER Thiruvananthapuram", "IISER Tirupati", "NISER Bhubaneswar", "TIFR", "TISS", "IIEST Shibpur", "IISWBM", "SNU", "Integral University", "J.C. Bose University"
        ]
    }
    
    # Create a list of all categories for the dropdown
    category_names = list(company_categories.keys())
    state_names = list(state_categories.keys())

    # Filtering based on GET params
    qualification = request.GET.get("qualification", "")
    company = request.GET.get("company", "")
    category = request.GET.get("category", "")
    state = request.GET.get("state", "")
    
    if qualification:
        jobs = [job for job in jobs if qualification.lower() in str(job.get("Qualification", "")).lower()]
    if company:
        jobs = [job for job in jobs if company == job.get("Recruitment Board", "")]
    if category:
        # Filter jobs by category
        category_companies = company_categories.get(category, [])
        jobs = [job for job in jobs if job.get("Recruitment Board", "") in category_companies]
    if state:
        # Filter jobs by state
        state_companies = state_categories.get(state, [])
        jobs = [job for job in jobs if job.get("Recruitment Board", "") in state_companies]

    # Get user's wishlist items
    if request.user.is_authenticated:
        wishlist_items = WishlistItem.objects.filter(user=request.user).values_list('job_details', flat=True)
    else:
        wishlist_items = []

    context = {
        "jobs": jobs,
        "qualifications": qualifications,
        "companies": companies,
        "company_categories": company_categories,
        "category_names": category_names,
        "state_categories": state_categories,
        "state_names": state_names,
        "selected_qualification": qualification,
        "selected_company": company,
        "selected_category": category,
        "selected_state": state,
        "wishlist_items": list(wishlist_items),  # Convert QuerySet to list
    }
    return render(request, 'home.html', context)

def chatbot(request):
    initial_message = ''
    
    # Check if we're coming from the Get Details button
    if request.GET.get('job_details') == 'true':
        # Construct the job details message
        job_details = {
            'Post Date': request.GET.get('post_date', ''),
            'Name': request.GET.get('name', ''),
            'Post': request.GET.get('post', ''),
            'Qualification': request.GET.get('qualification', ''),
            'Last Date': request.GET.get('last_date', ''),
            'Advt No': request.GET.get('advt_no', '')
        }
        
        # Filter out empty values
        job_details = {k: v for k, v in job_details.items() if v}
        
        if job_details:
            # Create a formatted message for the chatbot
            initial_message = "Roadmap for:\n\n" + \
                            "\n".join([f"\n{k}: {v}" for k, v in job_details.items()])

    if request.method == "POST":
        message = request.POST.get('message', '')
        response = get_gemini_response(message)
        
        if request.user.is_authenticated:
            ChatHistory.objects.create(
                user=request.user,
                query=message,
                response=response,
                job_details=job_details if 'job_details' in locals() else ''
            )
            
        return JsonResponse({'response': response})
    
    return render(request, 'chatbot.html', {'initial_message': initial_message})

@login_required
def dashboard(request):
    """
    Render the dashboard with job data from CSV
    """
    csv_file = os.path.join(os.path.dirname(__file__), "freejobalert_latest_notifications.csv")
    
    try:
        # Read CSV file into a pandas DataFrame
        df = pd.read_csv(csv_file)
        
        # Basic statistics
        total_jobs = len(df)
        
        # Jobs by date - handle different date formats
        df['Post Date'] = pd.to_datetime(df['Post Date'], errors='coerce', dayfirst=True)
        # Remove rows with invalid dates
        df = df.dropna(subset=['Post Date'])
        jobs_by_date = df['Post Date'].value_counts().sort_index()
        # Convert Timestamp keys to strings
        jobs_by_date = {str(k.date()): int(v) for k, v in jobs_by_date.items()}
        
        # Qualification distribution
        qualification_distribution = df['Qualification'].value_counts().to_dict()
        
        # Prepare data for charts
        data = {
            'total_jobs': total_jobs,
            'jobs_by_date': json.dumps(jobs_by_date, indent=2, sort_keys=True, default=str),
            'qualification_distribution': json.dumps(qualification_distribution, indent=2, sort_keys=True, default=str),
        }
        
        return render(request, 'dashboard.html', {'data': data})
    
    except Exception as e:
        return render(request, 'dashboard.html', {'error': str(e)})

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
from .models import WishlistItem
from django.db import IntegrityError
import traceback

@csrf_exempt
def toggle_wishlist(request):
    if request.method == 'POST' and request.user.is_authenticated:
        job_details_str = request.POST.get('job_details')

        if not job_details_str:
            return JsonResponse({'status': 'error', 'message': 'Job details missing'})

        try:
            job_details = json.loads(job_details_str)
        except json.JSONDecodeError as e:
            return JsonResponse({'status': 'error', 'message': 'Invalid job details format'})

        # Convert job_details to a string for comparison
        job_details_str = json.dumps(job_details, sort_keys=True)

        # Check if the item is already in the wishlist
        try:
            existing_item = WishlistItem.objects.filter(
                user=request.user,
                job_details__contains=job_details_str
            ).first()
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': 'Error checking wishlist'})

        if existing_item:
            # Remove from wishlist
            try:
                existing_item.delete()
                return JsonResponse({'status': 'removed', 'message': 'Removed from wishlist'})
            except Exception as e:
                return JsonResponse({'status': 'error', 'message': 'Error removing from wishlist'})
        else:
            # Add to wishlist
            try:
                WishlistItem.objects.create(user=request.user, job_details=job_details)
                return JsonResponse({'status': 'added', 'message': 'Added to wishlist'})
            except IntegrityError as e:
                return JsonResponse({'status': 'error', 'message': 'Item already exists in wishlist'})
            except Exception as e:
                return JsonResponse({'status': 'error', 'message': 'Error adding to wishlist'})
    else:
        return JsonResponse({'status': 'error', 'message': 'Invalid request'})

