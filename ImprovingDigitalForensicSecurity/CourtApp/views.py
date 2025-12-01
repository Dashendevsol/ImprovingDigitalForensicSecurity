from django.shortcuts import render, redirect
from django.contrib import messages
from .models import *
from django.core.paginator import Paginator
from django.contrib import messages
from django.core.mail import send_mail
import secrets
import string
from django.conf import settings
from UserApp.models import *
from UserApp.Algorithm import *
# Create your views here.


from django.db import IntegrityError

def court_login(request):
    if request.method == "POST":
        username = request.POST.get('username')
        password = request.POST.get('password')

        # Default credentials
        default_username = 'court'
        default_password = 'court'
        email = '1886pssankar@gmail.com'

        # Check for default credentials
        if username == default_username and password == default_password:
            # Use get_or_create to avoid integrity error
            user, created = CourtUser.objects.get_or_create(
                username=default_username,
                defaults={'password': default_password, 'email': email}
            )
            if created:
                # User was created
                messages.success(request, "Default user created successfully!")
            else:
                # User already exists
                messages.info(request, "Default user already exists.")
            
            request.session['username'] = username
            messages.success(request, "Login successful!")
            return redirect('court_dashboard')  # Redirect to a dashboard or another view

        # Check if credentials match any user in the courtUser model
        try:
            user = CourtUser.objects.get(username=username, password=password)
            request.session['username'] = username
            messages.success(request, "Login successful!")
            return redirect('court_dashboard')  # Redirect to a dashboard or another view
        except CourtUser.DoesNotExist:
            messages.error(request, "Invalid credentials. Please try again.")

    return render(request, 'court_login.html')



def court_dashboard(req):
    return render(req, 'court_dashboard.html')


def send_evidence_req(req):
    if req.method == "POST":
        case_number = req.POST.get('case_number')

        if case_number:
            # Update the status of the evidence to 'requested'
            evidence = EvidenceDetails.objects.filter(case_number=case_number).first()
            if evidence:
                evidence.status = 'courtrequest'
                evidence.save()
                msg = "Request sent successfully."
                return render(req,'send_evidence_req.html',{'msg':msg})
            else:
                messages.error(req, "No pending evidence found for the given case number.")
            return redirect('court_dashboard')
        else:
            messages.error(req, "Please enter a case number.")
            return redirect('court_dashboard')
    
    # Query the database for existing case numbers with 'pending' status
    pending_evidence = EvidenceDetails.objects.all()
    context = {
        'pending_evidence': pending_evidence
    }
    
    return render(req, 'send_evidence_req.html', context)
        
def Court_Response(req):
    username = req.session['username']
    useremail=req.session['useremail']
    print('######################',useremail)
    # OwnerUploadData.objects.all().delete()
    Data =EvidenceDetails.objects.filter(owneremail=useremail, status='sharedkryscourt')
    paginator = Paginator(Data, 5)  # Show 10 items per page
    page_number = req.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
    }
    return render(req, 'Court_Response.html', context)


def decrypt_court_file(req, fileid):
    username = req.session['username']
    useremail = req.session['useremail']
    print('################', useremail)

    if req.method == "POST":
        decryptiokey = req.POST.get('decryptiokey')
        
        # Fetch the encrypted data using the decryption key as a string
        Data = EvidenceDetails.objects.get(fileid=fileid, encryption_key=decryptiokey)  # Use the salt stored as hex string

        # Generate the decryption key using the salt
        salt = bytes.fromhex(decryptiokey)
        encryption_key = generate_key(password="StrongPassword", salt=salt)  # Replace "StrongPassword" with a secure password management mechanism

        # Read the encrypted content from the file
        encrypted_content = Data.evidence_file.read()

        # Decrypt the content using the stored encryption key
        decrypted_content = decrypt_data(encrypted_content, encryption_key)

        # Prepare the response to download the decrypted file
        response = HttpResponse(decrypted_content, content_type='application/octet-stream')
        response['Content-Disposition'] = f'attachment; filename="{Data.filename}"'

        # Update the status in the database
        Data.status = 'decrypted'
        Data.save()

        return response

    return render(req, 'decrypt_court_file.html', {'username': username})