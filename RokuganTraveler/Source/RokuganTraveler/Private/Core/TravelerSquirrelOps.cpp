#include "Core/TravelerSquirrelOps.h"

#include <cmath>
#include <cstdio>

namespace
{
	using EKind = FTravelerValue::EKind;

	bool IsArrayOrTable(const FTravelerValue& V)
	{
		return V.IsArray() || V.IsTable();
	}

	FString ArithError(TCHAR Op, const FTravelerValue& A, const FTravelerValue& B)
	{
		// Squirrel: "arith op %c on between '%s' and '%s'"
		return FString::Printf(TEXT("arith op %c on between '%s' and '%s'"), Op, FTravelerValue::KindName(A.GetKind()), FTravelerValue::KindName(B.GetKind()));
	}

	/** Identity of a shared array/table, for same-kind ordering and equality. */
	const void* Identity(const FTravelerValue& V)
	{
		return V.IsArray() ? static_cast<const void*>(&V.AsArray()) : static_cast<const void*>(&V.AsTable());
	}
}

FString FTravelerSquirrelOps::ToSquirrelString(const FTravelerValue& V)
{
	switch (V.GetKind())
	{
	case EKind::String:
		return V.AsString();
	case EKind::Int:
		return FString::Printf(TEXT("%lld"), static_cast<long long>(V.AsInt()));
	case EKind::Float:
	{
		// %g through the C runtime, exactly as Squirrel's ToString.
		char Buffer[64];
		std::snprintf(Buffer, sizeof(Buffer), "%g", V.AsFloat());
		return FString(ANSI_TO_TCHAR(Buffer));
	}
	case EKind::Bool:
		return V.AsBool() ? TEXT("true") : TEXT("false");
	case EKind::Null:
		return TEXT("null");
	case EKind::Array:
		return FString::Printf(TEXT("(array : 0x%p)"), Identity(V));
	case EKind::Table:
		return FString::Printf(TEXT("(table : 0x%p)"), Identity(V));
	}
	return FString();
}

bool FTravelerSquirrelOps::Arith(EArith Op, const FTravelerValue& A, const FTravelerValue& B, FTravelerValue& Out, FString& OutError)
{
	static const TCHAR OpChars[] = {TEXT('+'), TEXT('-'), TEXT('*'), TEXT('/'), TEXT('%')};
	const TCHAR OpChar = OpChars[static_cast<int32>(Op)];

	if (A.IsInt() && B.IsInt())
	{
		const int64 I1 = A.AsInt(), I2 = B.AsInt();
		switch (Op)
		{
		case EArith::Add:
			Out = FTravelerValue::MakeInt(static_cast<int64>(static_cast<uint64>(I1) + static_cast<uint64>(I2)));
			return true;
		case EArith::Sub:
			Out = FTravelerValue::MakeInt(static_cast<int64>(static_cast<uint64>(I1) - static_cast<uint64>(I2)));
			return true;
		case EArith::Mul:
			Out = FTravelerValue::MakeInt(static_cast<int64>(static_cast<uint64>(I1) * static_cast<uint64>(I2)));
			return true;
		case EArith::Div:
			if (I2 == 0)
			{
				OutError = TEXT("division by zero");
				return false;
			}
			if (I2 == -1 && I1 == MIN_int64)
			{
				OutError = TEXT("integer overflow");
				return false;
			}
			Out = FTravelerValue::MakeInt(I1 / I2);
			return true;
		case EArith::Mod:
			if (I2 == 0)
			{
				OutError = TEXT("modulo by zero");
				return false;
			}
			Out = FTravelerValue::MakeInt((I2 == -1) ? 0 : I1 % I2);
			return true;
		}
	}
	if (A.IsNumber() && B.IsNumber())
	{
		const double F1 = A.AsNumber(), F2 = B.AsNumber();
		double R = 0.0;
		switch (Op)
		{
		case EArith::Add:
			R = F1 + F2;
			break;
		case EArith::Sub:
			R = F1 - F2;
			break;
		case EArith::Mul:
			R = F1 * F2;
			break;
		case EArith::Div:
			R = F1 / F2;
			break;
		case EArith::Mod:
			R = std::fmod(F1, F2);
			break;
		}
		Out = FTravelerValue::MakeFloat(R);
		return true;
	}
	if (Op == EArith::Add && (A.IsString() || B.IsString()))
	{
		Out = FTravelerValue::MakeString(ToSquirrelString(A) + ToSquirrelString(B));
		return true;
	}
	OutError = ArithError(OpChar, A, B);
	return false;
}

bool FTravelerSquirrelOps::Equals(const FTravelerValue& A, const FTravelerValue& B)
{
	if (A.GetKind() == B.GetKind())
	{
		return A.IdenticalTo(B);
	}
	if (A.IsNumber() && B.IsNumber())
	{
		return A.AsNumber() == B.AsNumber();
	}
	return false;
}

bool FTravelerSquirrelOps::Compare(const FTravelerValue& A, const FTravelerValue& B, int32& OutOrder, FString& OutError)
{
	if (A.GetKind() == B.GetKind())
	{
		switch (A.GetKind())
		{
		case EKind::Null:
			OutOrder = 0;
			return true;
		case EKind::Bool:
			OutOrder = (A.AsBool() == B.AsBool()) ? 0 : (A.AsBool() ? 1 : -1);
			return true;
		case EKind::Int:
			OutOrder = (A.AsInt() == B.AsInt()) ? 0 : (A.AsInt() < B.AsInt() ? -1 : 1);
			return true;
		case EKind::Float:
		{
			// ObjCmp checks raw bits first (so an identical NaN orders as 0), then `<`.
			const double F1 = A.AsFloat(), F2 = B.AsFloat();
			const bool bSameBits = FMemory::Memcmp(&F1, &F2, sizeof(double)) == 0;
			OutOrder = bSameBits ? 0 : (F1 < F2 ? -1 : 1);
			return true;
		}
		case EKind::String:
		{
			// scstrcmp: code-unit order.
			const int32 C = FCString::Strcmp(*A.AsString(), *B.AsString());
			OutOrder = C == 0 ? 0 : (C < 0 ? -1 : 1);
			return true;
		}
		case EKind::Array:
		case EKind::Table:
		{
			const void* P1 = Identity(A);
			const void* P2 = Identity(B);
			OutOrder = P1 == P2 ? 0 : (P1 < P2 ? -1 : 1);
			return true;
		}
		}
	}
	if (A.IsNumber() && B.IsNumber())
	{
		const double F1 = A.AsNumber(), F2 = B.AsNumber();
		OutOrder = F1 == F2 ? 0 : (F1 < F2 ? -1 : 1);
		return true;
	}
	if (A.IsNull())
	{
		OutOrder = -1;
		return true;
	}
	if (B.IsNull())
	{
		OutOrder = 1;
		return true;
	}
	OutError = FString::Printf(TEXT("comparison between '%s' and '%s'"), FTravelerValue::KindName(A.GetKind()), FTravelerValue::KindName(B.GetKind()));
	return false;
}
