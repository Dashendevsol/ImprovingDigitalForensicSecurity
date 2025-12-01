from django.db import models
import uuid

# class UserRegistration(models.Model):
#     name = models.CharField(max_length=100, null=True, blank=True)
#     email = models.EmailField(max_length=50, null=True, blank=True)
#     phone = models.CharField(max_length=15, null=True, blank=True)
#     address = models.CharField(max_length=100, null=True, blank=True)
#     password = models.CharField(max_length=128)  # Consider hashing passwords
#     status = models.CharField(max_length=20, default='pending')

#     class Meta:
#         db_table = "user_registration"

class UserRegistration(models.Model):
    username = models.CharField(max_length=255, unique=True, null=True)
    email = models.EmailField(unique=True, null=True)
    phone = models.CharField(max_length=15, null=True)
    address = models.TextField(null=True)
    password_hash = models.CharField(max_length=255, null=True)
    secret_key = models.TextField(null=True)  # AES-Encrypted Secret Key
    aes_key = models.TextField(null=True)  # AES Key for decryption
    block_hash = models.CharField(max_length=255, null=True)
    signature = models.CharField(max_length=255, null=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True)
    otp = models.CharField(max_length=100, null=True)
    status = models.CharField(max_length=100, default='pending', null=True)

    def __str__(self):
        return self.username

    class Meta:
        db_table = 'user_registration'

class EvidenceDetails(models.Model):
    fileid = models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True)
    file_hash = models.CharField(max_length=64)
    owneremail = models.EmailField()
    ownername = models.CharField(max_length=255)
    case_number = models.CharField(max_length=255)
    evidence_type = models.CharField(max_length=255)
    filename = models.CharField(max_length=255, blank=True)
    evidence_file = models.FileField(upload_to='evidencefiles/')
    encryption_key = models.TextField()
    evidence_description = models.TextField()
    status = models.CharField(max_length=50, default='requested')

    def __str__(self):
        return self.filename or str(self.fileid)

    class Meta:
        db_table = "evidence_details"
