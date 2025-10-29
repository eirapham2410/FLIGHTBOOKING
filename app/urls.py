from django.contrib import admin
from . import views
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import AirlineViewSet, AirportViewSet
#from .views import test_db_connection

router = DefaultRouter()
router.register(r'airlines', AirlineViewSet)
router.register(r'airports', AirportViewSet)

urlpatterns = [
    path('', views.home, name="home"),
    path('api/', include(router.urls)),
    path('register/', views.register, name="register"),
    path('login/', views.loginPage, name="login"),
    path('logout/', views.logoutPage, name="logout"),
    path('search/', views.search, name="search"),
    path('search_results/', views.search_flights, name='search_results'),
    path('search_flights/', views.search_flights, name='search_flights'),
    path('statistics_report/', views.statistics_report, name='statistics_report'),
    path('export_excel/', views.export_statistics_excel, name='export_excel'),
    path('add_flight/', views.add_flight, name='add_flight'),
    path('edit_flight/<int:id>/', views.edit_flight, name='edit_flight'),
    path('delete_flight/<int:id>/', views.delete_flight, name='delete_flight'),
    path('edit_ticket/<int:ticket_id>/', views.edit_ticket, name='edit_ticket'),
    path('delete_ticket/<int:ticket_id>/', views.delete_ticket, name='delete_ticket'),
    path('content/', views.contentPage, name="content"),
    path('contents/add/', views.add_content, name='add_content'),
    path('contents/edit/<int:id>/', views.edit_content, name='edit_content'),
    path('contents/delete/<int:id>/', views.delete_content, name='delete_content'),
    path('book_ticket/', views.book_ticket, name='book_ticket'),
    path('airports/add/', views.add_airport, name='add_airport'),
    path('airports/edit/<int:id>/', views.edit_airport, name='edit_airport'),
    path('airports/delete/<int:id>/', views.delete_airport, name='delete_airport'),
    path('admin_airports/airports/search/', views.search_airports, name='search_airports'),
    path('airlines/add/', views.add_airline, name='add_airline'),
    path('airlines/edit/<int:id>/', views.edit_airline, name='edit_airline'),
    path('airlines/delete/<int:id>/', views.delete_airline, name='delete_airline'),
    path('admin_airlines/airlines/search/', views.search_airlines, name='search_airlines'),
    path('admin_home/', views.admin_home, name="admin_home"),
    path('admin_airlines/', views.admin_airlines, name="admin_airlines"),
    path('admin_airports/', views.admin_airports, name="admin_airports"),
    path('admin_contents/', views.admin_contents, name='admin_contents'),
    path('admin_flights/', views.admin_flights, name="admin_flights"),
    path('admin_ticket/', views.admin_ticket, name="admin_ticket"),
    path('my-tickets/', views.my_tickets, name='my_tickets'),
    path('ticket/<int:ticket_id>/', views.view_ticket, name='view_ticket'),
    path('ticket/<int:ticket_id>/pdf/', views.generate_ticket_pdf, name='generate_ticket_pdf'),
    path('ticket/<int:ticket_id>/cancel/', views.cancel_ticket, name='cancel_ticket'),
]