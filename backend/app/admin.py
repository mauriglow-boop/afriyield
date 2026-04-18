from django.contrib import admin
from django.contrib.admin import AdminSite
from django.template.response import TemplateResponse
from django.utils.translation import gettext_lazy as _
from django.urls import path

from .models import AnalyticsSnapshot, ProtocolMetrics, UserAnalytics, Transaction
from .services.analytics import AnalyticsService


class AfriAdminSite(AdminSite):
    site_header = _('AfriYield Admin Portal')
    site_title = _('AfriYield Admin')
    index_title = _('Analytics Dashboard')
    index_template = 'admin/custom_index.html'

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('analytics/', self.admin_view(self.analytics_overview), name='analytics-overview'),
        ]
        return custom_urls + urls

    def index(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context.update(self.get_dashboard_context())
        return super().index(request, extra_context=extra_context)

    def analytics_overview(self, request):
        context = self.each_context(request)
        context.update(self.get_dashboard_context())
        context['app_list'] = self.get_app_list(request)
        return TemplateResponse(request, 'admin/custom_index.html', context)

    def get_dashboard_context(self):
        analytics_service = AnalyticsService()
        protocols = analytics_service.get_protocols_comparison()
        latest_snapshot = AnalyticsSnapshot.objects.order_by('-snapshot_date').first()

        return {
            'analytics_summary': [
                {'label': _('Total Users'), 'value': UserAnalytics.objects.count()},
                {'label': _('Total Transactions'), 'value': Transaction.objects.count()},
                {'label': _('Total Protocols'), 'value': ProtocolMetrics.objects.count()},
                {'label': _('Last Snapshot'), 'value': latest_snapshot.snapshot_date.isoformat() if latest_snapshot else _('None')},
                {'label': _('Latest TVL'), 'value': latest_snapshot.total_tvl if latest_snapshot else _('None')},
                {'label': _('Average APY'), 'value': latest_snapshot.average_apy if latest_snapshot else _('None')},
                {'label': _('Total Yield Distributed'), 'value': latest_snapshot.total_yield_distributed if latest_snapshot else _('None')},
            ],
            'protocols': protocols,
            'analytics_snapshot': latest_snapshot,
        }


admin_site = AfriAdminSite(name='afri_admin')


class ProtocolMetricsAdmin(admin.ModelAdmin):
    list_display = ('protocol_name', 'apy', 'tvl', 'risk_score', 'risk_level', 'updated_at')
    search_fields = ('protocol_name', 'protocol_id')
    readonly_fields = ('created_at', 'updated_at')


class AnalyticsSnapshotAdmin(admin.ModelAdmin):
    list_display = ('snapshot_type', 'snapshot_date', 'total_tvl', 'total_users', 'average_apy', 'total_yield_distributed')
    list_filter = ('snapshot_type',)
    date_hierarchy = 'snapshot_date'
    readonly_fields = ('created_at',)


class UserAnalyticsAdmin(admin.ModelAdmin):
    list_display = ('user', 'portfolio_value', 'total_yield_earned', 'total_roi_percent', 'average_apy', 'portfolio_risk_score')
    search_fields = ('user__email', 'user__username')
    readonly_fields = ('created_at', 'updated_at')


class TransactionAdmin(admin.ModelAdmin):
    list_display = ('transaction_id', 'user', 'transaction_type', 'amount', 'asset', 'status', 'created_at')
    list_filter = ('transaction_type', 'status', 'payment_method')
    search_fields = ('transaction_id', 'user__email', 'tx_hash')
    date_hierarchy = 'created_at'
    readonly_fields = ('created_at', 'updated_at')


admin_site.register(ProtocolMetrics, ProtocolMetricsAdmin)
admin_site.register(AnalyticsSnapshot, AnalyticsSnapshotAdmin)
admin_site.register(UserAnalytics, UserAnalyticsAdmin)
admin_site.register(Transaction, TransactionAdmin)

# Replace the default admin site with the custom site instance
admin.site = admin_site
