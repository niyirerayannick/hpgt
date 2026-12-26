from django import forms
from .models import Inquiry
class InquiryForm(forms.ModelForm):
    category=forms.ChoiceField(choices=[(v,v) for v in ['General Inquiry','Partnership','Media','Projects','Volunteering','Complaints','Donations']])
    class Meta:
        model=Inquiry
        fields=['name','email','phone','category','subject','message']
