from django.shortcuts import render
from django.shortcuts import render,redirect, get_object_or_404
from .models import *
from django.contrib import messages
from django.core.mail import send_mail
import secrets
import string
from django.conf import settings
from .Algorithm import *
from django.core.paginator import Paginator
from django.http import HttpResponse
import hashlib
import binascii
from .models import UserRegistration,EvidenceDetails


#File handlers
import json
from django.core.files.base import ContentFile
import pandas as pd
from docx import Document
import PyPDF2
import pdfplumber

# Create your views here.



def index(req):
    return render(req, 'index.html')



def user_home(req):
    if req.session.get('useremail'):
        useremail = req.session.get('useremail')
        username = req.session.get('username')
        id = req.session.get('id')
        return render(req, 'user_home.html',{'username':username})
    else:
        return redirect('user_login')


def process_docx(filedata):
    doc = Document(filedata)
    full_text = [para.text for para in doc.paragraphs]
    return '\n'.join(full_text)

def process_pdf(filedata):
    full_text = []
    with pdfplumber.open(filedata) as pdf:
        for page in pdf.pages:
            full_text.append(page.extract_text())
    return '\n'.join(full_text)

def process_excel(filedata):
    df = pd.read_excel(filedata)
    return df.to_csv(index=False)

def process_csv(filedata):
    df = pd.read_csv(filedata)
    return df.to_csv(index=False)

def process_json(filedata):
    try:
        file_content = filedata.read().decode('utf-8')
        json_data = json.loads(file_content)
        return json.dumps(json_data, indent=4)  # Format JSON data with indentation
    except json.JSONDecodeError:
        return "Error decoding JSON file."
    

def is_duplicate(file_hash,useremail):
    print(55555555555555555,useremail)
    return EvidenceDetails.objects.filter(file_hash=file_hash,owneremail=useremail).exists()


def Upload_Files(req):
    # EvidenceDetails.objects.all().delete()
    # OwnerUploadData.objects.all().delete()
    useremail = req.session.get('useremail')
    username = req.session.get('username')
    
    if req.method == "POST":
        # Retrieve the current user
        user = UserRegistration.objects.get(email=useremail)

        # Get form data
        filedata = req.FILES.get('file')
        case_number = req.POST.get('case_number')
        evidence_type = req.POST.get('evidence_type')
        evidence_description = req.POST.get('evidence_description')

        if not filedata:
            msg = "No file selected for upload."
            return render(req, 'Upload_Files.html', {"msg": msg, 'username': username})
        
        # Read the file data to compute hash and prepare for encryption
        readdata = filedata.read()
        
        # Hash the file to check for duplicates
        file_hash = hashlib.sha256(readdata).hexdigest()

        if is_duplicate(file_hash, useremail):
            error = f" '{filedata.name}', File Content Already Existed! Try Another File. "
            return render(req, 'Upload_Files.html', {'error': error})

        # Generate a random salt and encryption key
        salt = os.urandom(16)
        encryption_key = generate_key(password="StrongPassword", salt=salt)  # Replace "StrongPassword" with a secure password management mechanism

        # Encrypt the file content
        encrypted_content = encrypt_data(readdata, encryption_key)

        # Save the encrypted content to a temporary ContentFile object
        file_instance = ContentFile(encrypted_content, name=filedata.name)

        # Save evidence details
        EvidenceDetails.objects.create(
            owneremail=useremail,
            ownername=username,
            # owner=owner_upload_data,
            case_number=case_number,
            evidence_type=evidence_type,
            filename=filedata.name,
            evidence_file=file_instance,
            encryption_key=salt.hex(),  # Store the salt as hex string for decryption key generation
            evidence_description=evidence_description,
            status="requested"
        )

        msg = f"{filedata.name} file uploaded and encrypted successfully."
        return render(req, 'Upload_Files.html', {"msg": msg, 'username': username})

    return render(req, 'Upload_Files.html', {'username': username})


def View_Encrypted(req):
    username = req.session['username']
    useremail=req.session['useremail']
    # OwnerUploadData.objects.all().delete()
    Data =EvidenceDetails.objects.filter(owneremail=useremail)
    paginator = Paginator(Data, 5)  # Show 10 items per page
    page_number = req.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
    }
    return render(req, 'View_Encrypted.html', context)

def view_encrypted_data(request, fileid):
    # Fetch the EvidenceDetails object with the given fileid
    data = get_object_or_404(EvidenceDetails, fileid=fileid)  # Use `id` to match the primary key field
    encrypted_content = data.evidence_file.read()  # Read the file content
    response = HttpResponse(encrypted_content, content_type='application/octet-stream')
    response['Content-Disposition'] = f'attachment; filename="{data.filename}"'
    return response  


def View_Response(req):
    username = req.session['username']
    useremail=req.session['useremail']
    # OwnerUploadData.objects.all().delete()
    Data =EvidenceDetails.objects.filter(owneremail=useremail, status='decryptionshared')
    paginator = Paginator(Data, 5)  # Show 10 items per page
    page_number = req.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
    }
    return render(req, 'View_Response.html', context)


def decrypt_file(req, case_number):
    username = req.session['username']
    useremail = req.session['useremail']

    if req.method == "POST":
        decryptiokey = req.POST.get('decryptiokey')
        
        # Fetch the encrypted data using the decryption key as a string
        Data = EvidenceDetails.objects.filter(encryption_key=decryptiokey, case_number=case_number).first()  # Use the salt stored as hex string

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

    return render(req, 'Decrypt_File.html', {'username': username})


def Court_Request(req):
    username = req.session['username']
    useremail=req.session['useremail']
    # OwnerUploadData.objects.all().delete()
    Data =EvidenceDetails.objects.filter(owneremail=useremail, status='courtrequest')
    paginator = Paginator(Data, 5)  # Show 10 items per page
    page_number = req.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
    }   
    return render(req, 'Court_Request.html', context)


def Share_Keys(request, fileid):
    username = request.session.get('username')
    useremail = request.session.get('useremail')

    if not username or not useremail:
        # Handle missing session information
        return render(request, 'error.html', {'error': 'Session information is missing.'})
    
    # Fetch data from the database
    data = EvidenceDetails.objects.filter(owneremail=useremail, fileid=fileid, status='courtrequest')

    # Convert bytes to strings and join them
    encryption_keys = ', '.join(item.encryption_key for item in data)  # Decode bytes to str

    # Prepare the email details
    email_subject = 'Keys shared to admin, can decrypt it and download the files'
    email_message = (
        f'Hello Admin,\n\n'
        f'These are the keys to decrypt the files: {encryption_keys}\n\n'
        f'Thank you for registering with us!\n\n'
        f'Here are your registration details:\n\n'
        f'User Name: {username}\n\n'
        f'Please keep this information safe.\n\n'
        f'Best regards,\n'
        f'Your Website Team'
    )

    try:
        # Send the email to admin
        send_mail(
            email_subject,
            email_message,
            settings.EMAIL_HOST_USER,  # Sender email address
            ['1886pssankar@gmail.com']       # Recipient email address
        )
    except Exception as e:
        # Handle email sending error
        return render(request, 'error.html', {'error': f'Error sending email: {str(e)}'})

    # Update the status of the evidence details
    EvidenceDetails.objects.filter(owneremail=useremail, fileid=fileid, status='courtrequest').update(status='sharedkryscourt')
    return redirect('Court_Request')

    # Render the response with appropriate context
    return render(request, 'Court_Request.html', {'username': username})

def deleteFile(request, fileid):
    deleteFile = EvidenceDetails.objects.filter(fileid=fileid)
    deleteFile.delete()
    return redirect('View_Encrypted')


from  .sbvm import *
from django.shortcuts import render
from django.contrib.auth.hashers import make_password
from django.http import JsonResponse
from .models import UserRegistration
from .sbvm import (
    generate_secret_key, create_block_data, sign_block, calculate_block_hash, encrypt_secret_key, generate_aes_key
)
def user_Registration(request):
    # UserModel.objects.all().delete()
    if request.method == "POST":
        # Retrieve the user data from the request
        username = request.POST['username']
        email = request.POST['useremail']
        phone = request.POST['userphone']
        address = request.POST['useraddress']
        password = request.POST['userpassword']
        confirm_password = request.POST['confirmpassword']
        
        
        # Validate passwords
        if password != confirm_password:
            return JsonResponse({'status': 'Passwords do not match!'}, status=400)

        # Hash password securely
        password_hash = make_password(password)

        # Generate secret key using EEO
        secret_key = generate_secret_key()

        # Generate AES key
        aes_key = generate_aes_key()

        # Encrypt the secret key using AES
        encrypted_secret_key = encrypt_secret_key(secret_key, aes_key)

        # Create authentication block
        block_data = create_block_data(username, email, phone, address, password_hash)

        # Compute block hash
        block_hash = calculate_block_hash(block_data)

        print(block_hash)

        # Sign the block
        signature = sign_block(block_hash, secret_key)

        # Save user to database
        user = UserRegistration.objects.create(
            username=username,
            email=email,
            phone=phone,
            address=address,
            password_hash=password_hash,
            secret_key=encrypted_secret_key,
            aes_key=aes_key,  # Save AES key for decryption
            block_hash=block_hash,
            signature=signature
        )
        user.save()
        return redirect('user_login')
        # return JsonResponse({'status': 'User registered successfully!'}, status=201)
    
    
    return render(request, 'user_registration.html')



from django.http import JsonResponse
from django.shortcuts import render
from .models import UserRegistration
from .sbvm import calculate_block_hash, verify_block, decrypt_secret_key, create_block_data
from django.contrib.auth.hashers import check_password
import random
def user_login(request):
    if request.method == "POST":
        email = request.POST['useremail']
        password = request.POST['userpassword']

        try:
            if UserRegistration.objects.filter(email=email, status= 'active').exists():

                user = UserRegistration.objects.get(email=email)
            else:
                msg = 'User Not Activated By Admin'
                return render(request, 'user_login.html',{'msg':msg})

        except UserRegistration.DoesNotExist:
            return JsonResponse({'status': 'User not found'}, status=404)

        # Decrypt secret key using AES
        secret_key = decrypt_secret_key(user.secret_key, user.aes_key)

        # Verify password
        if not check_password(password, user.password_hash):
            return JsonResponse({'status': 'Authentication failed'}, status=401)

        # # Verify authentication block
        # block_data = create_block_data(user.username, user.email, user.phone, user.address, user.password_hash)
        # block_hash = calculate_block_hash(block_data)

        if verify_block(user.block_hash, user.signature, secret_key):
            request.session['useremail'] = user.email
            request.session['username'] = user.username
            otp = random.randint(100000,999999)
            user.otp = otp
            email_subject = 'OTP Details'
            email_message = f'Hello {user.email},\n\nWelcome To Our Website!\n\nHere are your OTP details:\nEmail: {user.email}\nOTP: {user.otp}\n\nPlease keep this information safe.\n\nBest regards,\nYour Website Team'
            send_mail(email_subject, email_message, settings.EMAIL_HOST_USER, [user.email])
            user.save()

            return redirect('otp')
            
            # return JsonResponse({'status': 'Authentication successful'})
        else:
            return JsonResponse({'status': 'Authentication failed (invalid block signature)'}, status=401)

    return render(request, 'user_login.html')


def otp(request):
    if request.method == "POST":
        print('-----')
        email = request.session['useremail']
        print(email)
        otp1 = request.POST['otp1']
        otp2 = request.POST['otp2']
        otp3 = request.POST['otp3']
        otp4 = request.POST['otp4']
        otp5 = request.POST['otp5']
        otp6 = request.POST['otp6']
        otp = int(otp1+otp2+otp3+otp4+otp5+otp6)
        # otp = int(otp1+otp2+otp3+otp4)
        if UserRegistration.objects.filter(email=email, otp=otp).exists():
            return redirect('user_home')
        else:
            messages.success(request, 'Invalid Passsword!')
            return redirect('otp')
    return render(request, 'otp.html')

def userForgetPassWord(request):
    if request.method == "POST":
        userMail = request.POST.get('Email')
        print('$$$$$$$$$$$$$$$$$$$$', userMail)
        user = UserRegistration.objects.get(email=userMail)
        otp = random.randint(100000,999999)
        user.otp = otp
        email_subject = 'OTP Details'
        email_message = f'Hello {user.email},\n\nWelcome To Our Website!\n\nHere are your OTP details:\nEmail: {user.email}\nOTP: {user.otp}\n\nPlease keep this information safe.\n\nBest regards,\nYour Website Team'
        send_mail(email_subject, email_message, settings.EMAIL_HOST_USER, [user.email])
        user.save()
        return redirect('otp1', mail=userMail)
    return render(request, 'userForgetPassWord.html')

def otp1(request, mail):
    if request.method == "POST":
        print('-----')
        email = request.session['useremail']
        print(mail)
        otp1 = request.POST['otp1']
        otp2 = request.POST['otp2']
        otp3 = request.POST['otp3']
        otp4 = request.POST['otp4']
        otp5 = request.POST['otp5']
        otp6 = request.POST['otp6']
        otp = int(otp1+otp2+otp3+otp4+otp5+otp6)
        # otp = int(otp1+otp2+otp3+otp4)
        if UserRegistration.objects.filter(email=mail, otp=otp).exists():
            return redirect('user_home')
        else:
            messages.success(request, 'Invalid Passsword!')
            return redirect('otp')
    return render(request, 'otp.html')