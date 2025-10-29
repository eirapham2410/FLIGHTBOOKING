from django.contrib import admin
from .models import *
# Register your models here.

# admin.site.register(User)

admin.site.register(Airport)
admin.site.register(Airline)
admin.site.register(Flight)
admin.site.register(Customer)
admin.site.register(OrderTicket)
admin.site.register(Content)