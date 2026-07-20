import uuid
from datetime import date, timedelta
from decimal import Decimal

from fastapi import HTTPException, status

from app.services.base import BaseService
from app.services.attendance import AttendanceService
from app.repositories.leave import LeaveTypeRepository, LeaveBalanceRepository, LeaveRequestRepository
from app.models.leave import LeaveType, LeaveRequest, LeaveRequestStatus


class LeaveTypeService(BaseService[LeaveType]):
    def __init__(self, repository: LeaveTypeRepository):
        super().__init__(repository)


class LeaveRequestService(BaseService[LeaveRequest]):
    def __init__(self, repository: LeaveRequestRepository, balance_repo: LeaveBalanceRepository,
                 leave_type_repo: LeaveTypeRepository, attendance_service: AttendanceService):
        super().__init__(repository)
        self.repository: LeaveRequestRepository = repository
        self.balance_repo = balance_repo
        self.leave_type_repo = leave_type_repo
        self.attendance_service = attendance_service

    def before_create(self, obj: LeaveRequest) -> None:
        if obj.end_date < obj.start_date:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="end_date cannot be before start_date")
        obj.days_count = Decimal((obj.end_date - obj.start_date).days + 1)

    def approve(self, request_id: uuid.UUID, approver_employee_id: uuid.UUID) -> LeaveRequest:
        req = self.get_or_404(request_id)
        if req.status != LeaveRequestStatus.PENDING:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Cannot approve request in status '{req.status}'")

        leave_type = self.leave_type_repo.get(req.leave_type_id)
        balance = self.balance_repo.get_or_create(
            req.employee_id, req.leave_type_id, req.start_date.year,
            default_days=Decimal(leave_type.default_days_per_year) if leave_type else Decimal("0"),
        )
        if balance.balance_days < req.days_count:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Insufficient leave balance: have {balance.balance_days}, need {req.days_count}",
            )

        balance.balance_days -= req.days_count
        self.balance_repo.update(balance)

        req.status = LeaveRequestStatus.APPROVED
        req.approved_by_id = approver_employee_id
        req = self.repository.update(req)

        # Mark attendance as ON_LEAVE for every day in range
        d = req.start_date
        while d <= req.end_date:
            self.attendance_service.mark_on_leave(req.tenant_id, req.employee_id, d)
            d += timedelta(days=1)

        return req

    def reject(self, request_id: uuid.UUID) -> LeaveRequest:
        req = self.get_or_404(request_id)
        if req.status != LeaveRequestStatus.PENDING:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Cannot reject request in status '{req.status}'")
        req.status = LeaveRequestStatus.REJECTED
        return self.repository.update(req)
