from django.db import models
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from django import forms
from .models import User

# Create your models here.

class CreateUserForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
        return user



class Airport(models.Model):
    airport_name = models.CharField(max_length=500)
    city = models.CharField(max_length=50)
    nation = models.CharField(max_length=50)

    def __str__(self):
        return self.city

class Airline(models.Model):
    airline_name = models.CharField(max_length=200)
    nation = models.CharField(max_length=50)

    def __str__(self):
        return self.airline_name

class Flight(models.Model):
    departure = models.ForeignKey(Airport, on_delete=models.CASCADE, related_name='departing_flights')
    destination = models.ForeignKey(Airport, on_delete=models.CASCADE, related_name='arriving_flights')
    date_of_department = models.DateTimeField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    airline = models.ForeignKey(Airline, on_delete=models.CASCADE)
    business_seat_count = models.IntegerField(default=20)  
    economy_seat_count = models.IntegerField(default=80) 
    def total_seats(self):
        return self.business_seat_count + self.economy_seat_count

    def __str__(self):
        return f"{self.departure} -> {self.destination} ({self.date_of_department})"


class Customer(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    flight = models.ForeignKey(Flight, on_delete=models.CASCADE)
    phone = models.CharField(max_length=15)
    birthday = models.DateField()
    name = models.CharField(max_length=200, null=True, blank=True)
    def __str__(self):
        return self.name

class Seat(models.Model):
    SEAT_CLASSES = [
        ('economy', 'Hạng thường'),
        ('business', 'Hạng thương gia'),
    ]

    flight = models.ForeignKey(Flight, on_delete=models.CASCADE, related_name="seats")
    seat_number = models.CharField(max_length=20)  
    seat_class = models.CharField(max_length=10, choices=SEAT_CLASSES, default='economy')
    is_booked = models.BooleanField(default=False)

    class Meta:
        unique_together = ('flight', 'seat_number')

    def __str__(self):
        return f"{self.seat_number} ({self.get_seat_class_display()})"

class OrderTicket(models.Model):
    PAYMENT_STATUS = [
        ('unpaid', 'Chưa thanh toán'),
        ('paid', 'Đã thanh toán'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    customer_name = models.CharField(max_length=100)
    customer_email = models.EmailField()
    customer_phone = models.CharField(max_length=15)
    customer_birthday = models.DateField()
    flight = models.ForeignKey(Flight, on_delete=models.CASCADE)
    seat = models.ForeignKey(Seat, on_delete=models.CASCADE)
    seat_class = models.CharField(max_length=10, choices=Seat.SEAT_CLASSES, default='economy')
    price = models.DecimalField(max_digits=10, decimal_places=2)
    airline = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)
    payment_status = models.CharField(max_length=10, choices=PAYMENT_STATUS, default='unpaid')

    def __str__(self):
        return f"{self.customer_name} - {self.seat.seat_number} ({self.get_seat_class_display()})"

class Content(models.Model):
    title = models.CharField(max_length=200)
    content = models.CharField(max_length=5000, null=True)
    image = models.ImageField(upload_to='images/')

    def __str__(self):
        return self.title