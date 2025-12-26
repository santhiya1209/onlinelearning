from django.contrib import admin
from .models import Course, Module, Enrollment, Feedback, Payment


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'price')
    search_fields = ('title',)
    list_filter = ('price',)


@admin.register(Module)
class ModuleAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'course')
    list_filter = ('course',)
    search_fields = ('title',)


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ('id', 'student', 'course', 'progress')
    list_filter = ('course',)
    search_fields = ('student__username',)


@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ('id', 'student', 'course', 'rating')
    list_filter = ('rating', 'course')
    search_fields = ('student__username', 'course__title')


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'student',
        'course',
        'razorpay_order_id',
        'razorpay_payment_id',
        'paid'
    )
    list_filter = ('paid',)
    search_fields = ('razorpay_order_id', 'student__username')
