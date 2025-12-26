from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.conf import settings
import razorpay

from .models import Course, Enrollment, Feedback, Payment
from .forms import RegisterForm, FeedbackForm

# Initialize Razorpay client
client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))

# ------------------- User Authentication -------------------

def register_view(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(user.password)
            user.save()
            return redirect('login')
    else:
        form = RegisterForm()
    return render(request, 'register.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect('dashboard')
    return render(request, 'login.html')

def logout_view(request):
    logout(request)
    return redirect('home')

# ------------------- Courses & Dashboard -------------------

def home(request):
    courses = Course.objects.all()
    return render(request, 'home.html', {'courses': courses})

@login_required
def dashboard(request):
    enrollments = Enrollment.objects.filter(student=request.user)
    return render(request, 'dashboard.html', {'enrollments': enrollments})

@login_required
def course_detail(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    enrolled = Enrollment.objects.filter(student=request.user, course=course).exists()

    if request.method == 'POST' and 'feedback' in request.POST:
        form = FeedbackForm(request.POST)
        if form.is_valid():
            feedback = form.save(commit=False)
            feedback.student = request.user
            feedback.course = course
            feedback.save()
            return redirect('course_detail', course_id=course.id)
    else:
        form = FeedbackForm()

    return render(request, 'course_detail.html', {
        'course': course,
        'enrolled': enrolled,
        'form': form
    })

@login_required
def enroll_course(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    Enrollment.objects.get_or_create(student=request.user, course=course)
    return redirect('dashboard')

# ------------------- Payment & Razorpay -------------------

@login_required
def purchase_course(request, course_id):
    course = get_object_or_404(Course, id=course_id)

    # Prevent duplicate enrollment
    if Enrollment.objects.filter(student=request.user, course=course).exists():
        return render(request, 'course_detail.html', {
            'course': course,
            'error': 'You are already enrolled in this course.'
        })

    # Handle free courses
    if course.price < 1:
        Enrollment.objects.create(student=request.user, course=course)
        return render(request, 'payment_success.html', {
            'payment': None,
            'message': f"You have been successfully enrolled in the free course: {course.title}"
        })

    # Paid course: create payment record
    payment = Payment.objects.create(student=request.user, course=course)
    order_amount = course.price * 100  # amount in paise
    razorpay_order = client.order.create(dict(
        amount=order_amount,
        currency='INR',
        payment_capture='1'
    ))
    payment.razorpay_order_id = razorpay_order['id']
    payment.save()

    return render(request, 'payment.html', {
        'payment': payment,
        'course': course,
        'razorpay_order': razorpay_order,
        'RAZORPAY_KEY_ID': settings.RAZORPAY_KEY_ID
    })

@login_required
def payment_success(request):
    if request.method == "POST":
        payment_id = request.POST.get('razorpay_payment_id')
        order_id = request.POST.get('razorpay_order_id')

        # Safely get payment record
        payment = Payment.objects.filter(razorpay_order_id=order_id).first()
        if not payment:
            return redirect('home')

        payment.razorpay_payment_id = payment_id
        payment.paid = True
        payment.save()

        # Enroll student
        Enrollment.objects.get_or_create(student=request.user, course=payment.course)

        return render(request, 'payment_success.html', {'payment': payment})

# ------------------- Static Pages -------------------

def about(request):
    return render(request, 'about.html')

def contact(request):
    return render(request, 'contact.html')


@login_required
def purchase_course(request, course_id):
    course = get_object_or_404(Course, id=course_id)

    # Check if already enrolled
    if Enrollment.objects.filter(student=request.user, course=course).exists():
        return render(request, 'course_detail.html', {
            'course': course,
            'enrolled': True,
            'error': 'You are already enrolled in this course.'
        })

    # Free course
    if course.price < 1:
        Enrollment.objects.get_or_create(student=request.user, course=course)
        return render(request, 'payment_success.html', {'payment': None, 'message': 'Enrolled in free course.'})

    # Paid course: create Razorpay order
    payment = Payment.objects.create(student=request.user, course=course)
    order_amount = course.price * 100  # in paise
    razorpay_order = client.order.create(dict(
        amount=order_amount,
        currency='INR',
        payment_capture='1'
    ))
    payment.razorpay_order_id = razorpay_order['id']
    payment.save()

    return render(request, 'payment.html', {
        'payment': payment,
        'course': course,
        'razorpay_order': razorpay_order,
        'RAZORPAY_KEY_ID': settings.RAZORPAY_KEY_ID
    })
