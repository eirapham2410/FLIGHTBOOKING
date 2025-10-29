from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, JsonResponse
from .models import *
import json
from django.db.models import Q, Count, Sum, F
from django.urls import reverse
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages, admin
from django.db import connection
from django.contrib.auth.forms import UserCreationForm
from django import forms
from django.contrib.auth.decorators import login_required
from datetime import datetime, timedelta
from django.utils.dateparse import parse_datetime, parse_date
from django.contrib.auth.models import User
from django.utils import timezone
from django.db.models.functions import TruncDate
from django.contrib.auth.decorators import user_passes_test
from django.db.models.signals import post_save
from django.dispatch import receiver
import random
from django.template.loader import get_template
from xhtml2pdf import pisa
import io
from django.templatetags.static import static
from rest_framework import viewsets
from .serializers import *
from openpyxl import Workbook

# Create your views here.

class AirlineViewSet(viewsets.ModelViewSet):
    queryset = Airline.objects.all()
    serializer_class = AirlineSerializer

class AirportViewSet(viewsets.ModelViewSet):
    queryset = Airport.objects.all()
    serializer_class = AirportSerializer


def register(request):
    form = CreateUserForm()
    
    if request.method == "POST":
        form = CreateUserForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('login')
    context = {'form': form}
    return render(request, 'app/register.html', context)



def loginPage(request):
    if request.user.is_authenticated:
        return redirect('home')
        # return redirect('login')
    if request.method == "POST":
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('home')
        else:
            messages.error(request, 'Username or password is incorrect!')
    context = {}
    return render(request, 'app/login.html', context)



def logoutPage(request):
    logout(request)
    return redirect('login')

def home(request):
    if request.user.is_authenticated:
        user_not_login = "hidden"
        user_login = "show"
    else:
        user_not_login = "show"
        user_login = "hidden"
    contents = Content.objects.all()
    context = {'user_not_login':user_not_login, 'user_login':user_login, 'contents': contents}
    return render(request, 'app/home.html', context)


def superuser_required(user):
    return user.is_superuser

@user_passes_test(superuser_required)
def admin_home(request):
    total_flights = Flight.objects.count()
    total_tickets = OrderTicket.objects.count()
    total_revenue = OrderTicket.objects.aggregate(total=Sum('price'))['total'] or 0

    # Top 5 hãng có doanh thu cao nhất
    top_airlines = (
        OrderTicket.objects
        .values('airline')
        .annotate(total_revenue=Sum('price'))
        .order_by('-total_revenue')[:5]
    )

    # Doanh thu theo ngày
    from django.db.models.functions import TruncDate
    daily_revenue = (
        OrderTicket.objects
        .annotate(date=TruncDate('created_at'))
        .values('date')
        .annotate(total_revenue=Sum('price'))
        .order_by('date')
    )

    context = {
        'total_flights': total_flights,
        'total_tickets': total_tickets,
        'total_revenue': total_revenue,
        'top_airlines': top_airlines,
        'daily_revenue': daily_revenue,
    }
    return render(request, 'app/admin_home.html', context)

def contentPage(request):
    contents = Content.objects.all()
    context = {'contents': contents}
    return render(request, 'app/content.html', context)

def search(request):
    context = {}
    return render(request, 'app/search.html', context)




def search_flights(request):
    departure = request.GET.get('departure', '')
    destination = request.GET.get('destination', '')
    start_date = request.GET.get('start_date', '')
    min_price = request.GET.get('min_price', '')
    max_price = request.GET.get('max_price', '')
    passenger_count = request.GET.get('passenger_count', '1')  

    flights = Flight.objects.all()

    if departure:
        flights = flights.filter(departure__city__icontains=departure)
    if destination:
        flights = flights.filter(destination__city__icontains=destination)
    if start_date:
        flights = flights.filter(date_of_department=start_date)
    if min_price:
        flights = flights.filter(price__gte=min_price)
    if max_price:
        flights = flights.filter(price__lte=max_price)

    if passenger_count.isdigit():
        passenger_count = int(passenger_count)
        flights = flights.annotate(
            available_seats=Count('seats', filter=Q(seats__is_booked=False))
        ).filter(available_seats__gte=passenger_count)

    return render(request, 'app/search_results.html', {
        'flights': flights,
        'search_params': request.GET,
    })




def admin_search_flights(request):
    query = request.GET.get('query')
    flights = Flight.objects.all()

    if query:
        flights = flights.filter(
            Q(departure__icontains=query) |
            Q(destination__icontains=query) |
            Q(airline__icontains=query) |
            Q(date_of_department__icontains=query) |
            Q(return_date__icontains=query) |
            Q(price__icontains=query)
        )

    return render(request, 'app/search_flights.html', {'flights': flights, 'query': query})

def admin_flights(request):
    flights = Flight.objects.all()
    return render(request, 'app/admin_flights.html', {'flights': flights})





def add_flight(request):
    airports = Airport.objects.all()
    airlines = Airline.objects.all()

    if request.method == 'POST':
        departure_id = request.POST.get('departure')
        destination_id = request.POST.get('destination')
        airline_id = request.POST.get('airline')
        date_of_department = parse_datetime(request.POST.get('date_of_department'))
        business_seat_count = int(request.POST.get('business_seat_count'))
        economy_seat_count = int(request.POST.get('economy_seat_count'))
        price = float(request.POST.get('price'))

        departure_airport = Airport.objects.get(id=departure_id)
        destination_airport = Airport.objects.get(id=destination_id)
        selected_airline = Airline.objects.get(id=airline_id)

        Flight.objects.create(
            departure=departure_airport,
            destination=destination_airport,
            date_of_department=date_of_department,
            airline=selected_airline,
            business_seat_count=business_seat_count,
            economy_seat_count=economy_seat_count,
            price=price
        )

        messages.success(request, 'Chuyến bay mới đã được thêm thành công.')
        return redirect('admin_flights')

    return render(request, 'app/add_flight.html', {
        'airports': airports,
        'airlines': airlines
    })


def edit_flight(request, id):
    flight = get_object_or_404(Flight, id=id)

    if request.method == 'POST':
        date_of_department = request.POST.get('date_of_department')
        departure = request.POST.get('departure')
        destination = request.POST.get('destination')
        airline = request.POST.get('airline')
        business_seat_count = request.POST.get('business_seat_count')
        economy_seat_count = request.POST.get('economy_seat_count')
        price = request.POST.get('price')

        # Kiểm tra thông tin hợp lệ
        if all([date_of_department, departure, destination, airline, business_seat_count, economy_seat_count, price]):
            flight.date_of_department = parse_datetime(date_of_department)
            flight.departure = departure
            flight.destination = destination
            flight.airline = airline
            flight.business_seat_count = int(business_seat_count)
            flight.economy_seat_count = int(economy_seat_count)
            flight.price = float(price)

            flight.save()
            messages.success(request, 'Chuyến bay đã được cập nhật thành công.')
            return redirect('admin_flights')
        else:
            messages.error(request, 'Vui lòng điền đầy đủ thông tin.')

    return render(request, 'app/flight_form.html', {'flight': flight})

def delete_flight(request, id):
    flight = get_object_or_404(Flight, id=id)
    if request.method == 'POST':
        flight.delete()
        messages.success(request, 'Chuyến bay đã được xóa.')
        return redirect('admin_flights')
    return render(request, 'app/flight_confirm_delete.html', {'flight': flight})

def admin_airports(request):
    airports = Airport.objects.all()

    return render(request, 'app/admin_airports.html', {'airports': airports})

def search_airports(request):
    query = request.GET.get('query', '')
    airports = Airport.objects.all()

    if query:
        keywords = query.split()
        q_objects = Q()
        
        for keyword in keywords:
            q_objects |= Q(airport_name__icontains=keyword) | Q(city__icontains=keyword) | Q(nation__icontains=keyword)
        
        airports = airports.filter(q_objects)

    return render(request, 'app/admin_airports.html', {'airports': airports, 'query': query})
def add_airport(request):
    if request.method == 'POST':
        airport_name = request.POST.get('airport_name')
        city = request.POST.get('city')
        nation = request.POST.get('nation')

        if all([airport_name, city, nation]):
            Airport.objects.create(airport_name=airport_name, city=city, nation=nation)
            messages.success(request, 'Sân bay đã được thêm thành công.')
            return redirect('admin_airports')
        else:
            messages.error(request, 'Vui lòng điền đầy đủ thông tin.')
    
    return render(request, 'app/airport_form.html')

def edit_airport(request, id):
    airport = get_object_or_404(Airport, id=id)
    if request.method == 'POST':
        airport.airport_name = request.POST.get('airport_name')
        airport.city = request.POST.get('city')
        airport.nation = request.POST.get('nation')

        if all([airport.airport_name, airport.city, airport.nation]):
            airport.save()
            messages.success(request, 'Sân bay đã được cập nhật thành công.')
            return redirect('admin_airports')
        else:
            messages.error(request, 'Vui lòng điền đầy đủ thông tin.')

    return render(request, 'app/airport_form.html', {'airport': airport})

def delete_airport(request, id):
    airport = get_object_or_404(Airport, id=id)
    if request.method == 'POST':
        airport.delete()
        messages.success(request, 'Sân bay đã được xóa.')
        return redirect('admin_airports')
    return render(request, 'app/airport_confirm_delete.html', {'airport': airport})


def admin_airlines(request):
    airlines = Airline.objects.all()
    return render(request, 'app/admin_airlines.html', {'airlines': airlines})

def search_airlines(request):
    query = request.GET.get('query', '')
    airlines = Airline.objects.all()

    if query:
        airlines = airlines.filter(
            Q(airline_name__icontains=query) | 
            Q(nation__icontains=query)
        )

    return render(request, 'app/admin_airlines.html', {'airlines': airlines, 'query': query})

def add_airline(request):
    if request.method == 'POST':
        airline_name = request.POST.get('airline_name')
        nation = request.POST.get('nation')

        if all([airline_name, nation]):
            Airline.objects.create(airline_name=airline_name, nation=nation)
            messages.success(request, 'Hãng hàng không đã được thêm thành công.')
            return redirect('admin_airlines')
        else:
            messages.error(request, 'Vui lòng điền đầy đủ thông tin.')
    
    return render(request, 'app/airline_form.html')

def edit_airline(request, id):
    airline = get_object_or_404(Airline, id=id)
    if request.method == 'POST':
        airline.airline_name = request.POST.get('airline_name')
        airline.nation = request.POST.get('nation')

        if all([airline.airline_name, airline.nation]):
            airline.save()
            messages.success(request, 'Hãng hàng không đã được cập nhật thành công.')
            return redirect('admin_airlines')
        else:
            messages.error(request, 'Vui lòng điền đầy đủ thông tin.')

    return render(request, 'app/airline_form.html', {'airline': airline})

def delete_airline(request, id):
    airline = get_object_or_404(Airline, id=id)
    if request.method == 'POST':
        airline.delete()
        messages.success(request, 'Hãng hàng không đã được xóa.')
        return redirect('admin_airlines')
    return render(request, 'app/airline_confirm_delete.html', {'airline': airline})



def admin_contents(request):
    search_query = request.GET.get('search_query', '')

    contents = Content.objects.all()

    if search_query:
        contents = contents.filter(
            Q(title__icontains=search_query) |
            Q(content__icontains=search_query)
        )

    context = {
        'contents': contents,
    }
    return render(request, 'app/admin_contents.html', context)

def add_content(request):
    if request.method == 'POST':
        title = request.POST.get('tieude')
        content_text = request.POST.get('noidung')
        image = request.FILES.get('hinhanh')

        if title and content_text and image:
            Content.objects.create(
                title=title,
                content=content_text,
                image=image
            )
            messages.success(request, 'Bài viết đã được thêm thành công.')
            return redirect('admin_contents')
        else:
            messages.error(request, 'Vui lòng điền đầy đủ thông tin.')

    return render(request, 'app/content_form.html')

def edit_content(request, id):
    content = get_object_or_404(Content, id=id)
    if request.method == 'POST':
        content.title = request.POST.get('tieude')
        content.content = request.POST.get('noidung')
        if 'hinhanh' in request.FILES:
            content.image = request.FILES['hinhanh']
        content.save()
        messages.success(request, 'Bài viết đã được cập nhật thành công.')
        return redirect('admin_contents')

    return render(request, 'app/content_form.html', {'content': content})

def delete_content(request, id):
    content = get_object_or_404(Content, id=id)
    if request.method == 'POST':
        content.delete()
        messages.success(request, 'Bài viết đã được xóa.')
        return redirect('admin_contents')
    return render(request, 'app/content_confirm_delete.html', {'content': content})




def statistics_report(request):
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    keyword = request.GET.get('keyword')

    filters = Q()
    if start_date:
        filters &= Q(created_at__date__gte=start_date)
    if end_date:
        filters &= Q(created_at__date__lte=end_date)
    if keyword:
        filters &= (
            Q(customer_name__icontains=keyword) |
            Q(airline__icontains=keyword) |
            Q(flight__destination__city__icontains=keyword)
        )

    tickets = OrderTicket.objects.filter(filters)

    total_revenue = tickets.aggregate(total_revenue=Sum('price'))['total_revenue'] or 0

    revenue_by_airline = (
        tickets
        .values('airline')
        .annotate(total_revenue=Sum('price'))
    )

    revenue_by_destination = (
        tickets
        .values('flight__destination__city')
        .annotate(total_revenue=Sum('price'))
    )

    daily_revenue = (
        tickets
        .annotate(date=TruncDate('created_at'))
        .values('date')
        .annotate(total_revenue=Sum('price'), ticket_count=Count('id'))
    )

    context = {
        'total_revenue': total_revenue,
        'revenue_by_airline': revenue_by_airline,
        'revenue_by_destination': revenue_by_destination,
        'daily_revenue': daily_revenue,
        'start_date': start_date,
        'end_date': end_date,
        'keyword': keyword,
    }

    return render(request, 'app/statistics_report.html', context)

def export_statistics_excel(request):
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    keyword = request.GET.get('keyword')

    filters = Q()
    if start_date:
        filters &= Q(created_at__date__gte=start_date)
    if end_date:
        filters &= Q(created_at__date__lte=end_date)
    if keyword:
        filters &= (
            Q(customer_name__icontains=keyword) |
            Q(airline__icontains=keyword) |
            Q(flight__destination__city__icontains=keyword)
        )

    tickets = OrderTicket.objects.filter(filters)

    wb = Workbook()
    ws = wb.active
    ws.title = "Doanh thu"

    headers = ["Ngày tạo", "Tên khách hàng", "Hãng", "Điểm đến", "Số ghế", "Giá"]
    ws.append(headers)

    for ticket in tickets:
        ws.append([
            ticket.created_at.strftime('%Y-%m-%d'),
            ticket.customer_name,
            ticket.airline,
            ticket.flight.destination.city,
            ticket.seat.seat_number,
            float(ticket.price),
        ])

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    filename = f"bao_cao_doanh_thu_{datetime.now().strftime('%Y%m%d%H%M%S')}.xlsx"
    response['Content-Disposition'] = f'attachment; filename={filename}'
    wb.save(response)
    return response


#@login_required
def admin_ticket(request):
    search_query = request.GET.get('search_query', '')

    tickets = OrderTicket.objects.all()

    if search_query:
        tickets = tickets.filter(
            Q(customer_name__icontains=search_query) |
            Q(customer_email__icontains=search_query) |
            Q(customer_phone__icontains=search_query) |
            Q(flight__departure__city__icontains=search_query) |
            Q(flight__destination__city__icontains=search_query) |
            Q(flight__date_of_department__icontains=search_query) |
            Q(airline__icontains=search_query) |
            Q(seat__seat_number__icontains=search_query)
        )

    context = {
        'tickets': tickets,
    }
    return render(request, 'app/admin_ticket.html', context)




def book_ticket(request):
    flights = Flight.objects.all()
    selected_flight = None
    passenger_count = 1

    if request.method == "POST":
        flight_id = request.POST.get('flight_id')
        selected_flight = get_object_or_404(Flight, id=flight_id)

        try:
            passenger_count = int(request.POST.get('passenger_count') or 1)
        except ValueError:
            passenger_count = 1

        error_messages = []
        successful_tickets = 0

        for i in range(passenger_count):
            customer_name = request.POST.get(f'customer_name_{i}')
            customer_email = request.POST.get(f'customer_email_{i}')
            customer_phone = request.POST.get(f'customer_phone_{i}')
            customer_birthday = request.POST.get(f'customer_birthday_{i}')
            seat_class = request.POST.get(f'seat_class_{i}')

            if not (customer_name and customer_email and customer_phone and customer_birthday and seat_class):
                error_messages.append(f"Thông tin hành khách {i+1} không đầy đủ.")
                continue

            available_seats = list(Seat.objects.filter(
                flight=selected_flight,
                seat_class=seat_class,
                is_booked=False
            ))

            available_seat = random.choice(available_seats) if available_seats else None
            if not available_seat:
                error_messages.append(f"Hết ghế trống cho hạng {seat_class}.")
                continue

            seat_price = selected_flight.price + 100000 if seat_class == 'business' else selected_flight.price

            # Lưu vé
            order_ticket = OrderTicket(
                user=request.user if request.user.is_authenticated else None,
                customer_name=customer_name,
                customer_email=customer_email,
                customer_phone=customer_phone,
                customer_birthday=parse_date(customer_birthday),
                flight=selected_flight,
                seat=available_seat,
                seat_class=seat_class,
                price=seat_price,
                airline=selected_flight.airline
            )
            order_ticket.save()

            # Đánh dấu ghế đã đặt
            available_seat.is_booked = True
            available_seat.save()

            # Trừ ghế
            if seat_class == 'business':
                selected_flight.business_seat_count -= 1
            else:
                selected_flight.economy_seat_count -= 1
            selected_flight.save()

            # Lưu hành khách vào bảng Customer
            Customer.objects.create(
                user=request.user if request.user.is_authenticated else None,
                flight=selected_flight,
                phone=customer_phone,
                birthday=parse_date(customer_birthday),
                name=customer_name
            )

            successful_tickets += 1

        if successful_tickets > 0:
            messages.success(request, f"Đặt vé thành công cho {successful_tickets} hành khách!")
            return redirect('home')
        else:
            for error in error_messages:
                messages.error(request, error)

    elif request.method == "GET":
        flight_id = request.GET.get('flight_id')
        try:
            passenger_count = int(request.GET.get('passenger_count') or 1)
        except ValueError:
            passenger_count = 1

        if flight_id:
            selected_flight = get_object_or_404(Flight, id=flight_id)

    context = {
        'flights': flights,
        'selected_flight': selected_flight,
        'passenger_count': passenger_count,
    }

    return render(request, 'app/book_ticket.html', context)

def my_tickets(request):
    tickets = OrderTicket.objects.filter(user=request.user).select_related('flight', 'seat')
    context = {
        'tickets': tickets
    }
    return render(request, 'app/my_tickets.html', context)

def view_ticket(request, ticket_id):
    ticket = get_object_or_404(OrderTicket, id=ticket_id, user=request.user)
    context = {
        'ticket': ticket
    }
    return render(request, 'app/view_ticket.html', context)



def generate_ticket_pdf(request, ticket_id):
    ticket = get_object_or_404(OrderTicket, id=ticket_id)

    # 👉 Tạo URL tuyệt đối cho font Unicode (ví dụ: DejaVuSans.ttf)
    font_url = request.build_absolute_uri(static('fonts/dejavu-fonts-ttf-2.37/ttf/DejaVuSans.ttf'))

    # Load template
    template = get_template('app/ticket_pdf_template.html')
    html = template.render({
        'ticket': ticket,
        'font_url': font_url,  # Truyền vào context
    })

    # Tạo PDF
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="ticket_{ticket_id}.pdf"'

    result = io.BytesIO()
    pisa_status = pisa.CreatePDF(html, dest=result)

    if not pisa_status.err:
        response.write(result.getvalue())
        return response
    else:
        return HttpResponse('Lỗi khi tạo PDF', status=500)

def cancel_ticket(request, ticket_id):
    ticket = get_object_or_404(OrderTicket, id=ticket_id)

    # Chỉ cho phép hủy vé nếu email trùng với người đặt (tránh hủy vé người khác)
    if request.user.email != ticket.customer_email:
        messages.error(request, "Bạn không có quyền hủy vé này.")
        return redirect('my_tickets')

    flight = ticket.flight
    seat = ticket.seat

    # Đánh dấu ghế chưa được đặt
    if seat:
        seat.is_booked = False
        seat.save()

    # Cập nhật lại số ghế cho chuyến bay
    if ticket.seat_class == 'business':
        flight.business_seat_count += 1
    else:
        flight.economy_seat_count += 1
    flight.save()

    # Xóa vé
    ticket.delete()
    messages.success(request, "Hủy vé thành công và ghế đã được mở lại.")
    return redirect('my_tickets')

@receiver(post_save, sender=Flight)
def create_seats_for_flight(sender, instance, created, **kwargs):
    if created:
        print(f"Flight {instance.id} - Business: {instance.business_seat_count}, Economy: {instance.economy_seat_count}")

        for i in range(1, instance.business_seat_count + 1):
            Seat.objects.create(
                flight=instance,
                seat_number=f"{instance.id}-B{i}",
                seat_class='business'
            )

        for i in range(1, instance.economy_seat_count + 1):
            Seat.objects.create(
                flight=instance,
                seat_number=f"{instance.id}-E{i}",
                seat_class='economy'
            )


def edit_ticket(request, ticket_id):
    ticket = get_object_or_404(OrderTicket, id=ticket_id)

    # Lấy tất cả ghế chưa đặt hoặc là chính ghế của ticket hiện tại
    available_seats = Seat.objects.filter(
        flight=ticket.flight
    ).filter(
        models.Q(is_booked=False) | models.Q(id=ticket.seat.id)
    )

    if request.method == 'POST':
        seat_id = request.POST.get('seat')
        selected_seat = Seat.objects.get(id=seat_id)
        ticket.seat = selected_seat
        ticket.payment_status = request.POST.get('payment_status')
        ticket.price = request.POST.get('price')
        ticket.customer_name = request.POST.get('customer_name')
        ticket.customer_email = request.POST.get('customer_email')
        ticket.customer_phone = request.POST.get('customer_phone')
        ticket.customer_birthday = request.POST.get('customer_birthday')

        ticket.save()
        return redirect('admin_ticket')
    
    return render(request, 'app/edit_ticket.html', {
        'ticket': ticket,
        'available_seats': available_seats
    })


def delete_ticket(request, ticket_id):
    ticket = get_object_or_404(OrderTicket, id=ticket_id)
    
    if request.method == 'POST':
        seat_class = ticket.seat_class
        flight = ticket.flight

        # Mở khóa ghế đã đặt
        ticket.seat.is_booked = False
        ticket.seat.save()

        # Khôi phục số lượng ghế
        if seat_class == 'business':
            flight.business_seat_count += 1
        else:
            flight.economy_seat_count += 1
        flight.save()

        # Xóa vé
        ticket.delete()
        messages.success(request, "Xóa vé thành công!")
        return redirect('admin_ticket')

    return render(request, 'app/delete_ticket.html', {'ticket': ticket})


