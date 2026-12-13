#include "State/TravelerObjects.h"

#include "Data/TravelerDatabase.h"

DEFINE_LOG_CATEGORY_STATIC(LogTravelerObjects, Log, All);

// ---------------------------------------------------------------------------------------------- FTravelerItem

void FTravelerItem::SetLV(const FTravelerDatabase& Db, int64 InLV)
{
	// LV = Math.clamp(lv, 1, data["MAXLV"] || 1)
	int64 MaxLV = 1;
	if (const FTravelerValue* Data = Db.GetData(DataId))
	{
		if (const FTravelerValue* M = Data->Find(TEXT("MAXLV")); M && M->IsTruthy())
		{
			if (M->IsInt())
			{
				MaxLV = M->AsInt();
			}
			else
			{
				UE_LOG(LogTravelerObjects, Error, TEXT("%s: MAXLV is a %s, expected an integer"), *DataId, FTravelerValue::KindName(M->GetKind()));
			}
		}
	}
	LV = FMath::Clamp<int64>(InLV, 1, MaxLV);
}

// ---------------------------------------------------------------------------------------------- FTravelerPlayer

namespace
{
	/** convertPropertyValue(val, DATAIDS): `val.map(@(v) v && create(v))`. Null stays null; any string creates an object. */
	template <typename T>
	void ConvertDataIds(const FTravelerValue& List, const FString& PlayerId, const TCHAR* Field, TArray<TSharedPtr<T>>& Out)
	{
		Out.Reset();
		if (!List.IsArray())
		{
			UE_LOG(LogTravelerObjects, Error, TEXT("%s.%s is a %s, expected an array"), *PlayerId, Field, FTravelerValue::KindName(List.GetKind()));
			return;
		}
		for (const FTravelerValue& V : List.AsArray())
		{
			if (V.IsNull() || (V.IsBool() && !V.AsBool()))
			{
				Out.Add(nullptr); // falsy: `v && ...` yields the falsy value itself, an empty slot
				continue;
			}
			if (!V.IsString())
			{
				UE_LOG(LogTravelerObjects, Error, TEXT("%s.%s holds a %s, expected a data id"), *PlayerId, Field, FTravelerValue::KindName(V.GetKind()));
				Out.Add(nullptr);
				continue;
			}
			TSharedPtr<T> Obj = MakeShared<T>();
			Obj->DataId = V.AsString();
			Out.Add(Obj);
		}
	}

	/** `data[pid] ?? defval`. */
	const FTravelerValue& FieldOr(const FTravelerValue* Data, const TCHAR* Field, const FTravelerValue& Default)
	{
		const FTravelerValue* V = Data ? Data->Find(Field) : nullptr;
		return (V && !V->IsNull()) ? *V : Default;
	}

	int32 TypeListLength(const FTravelerDatabase& Db, const TCHAR* Field)
	{
		const FTravelerValue* Types = Db.GetTable(TEXT("type"));
		const FTravelerValue* List = Types ? Types->Find(Field) : nullptr;
		if (!List || !List->IsArray())
		{
			UE_LOG(LogTravelerObjects, Error, TEXT("type.json has no '%s' list"), Field);
			return 0;
		}
		return List->AsArray().Num();
	}
}

TSharedRef<FTravelerPlayer> FTravelerPlayer::Create(const FTravelerDatabase& Db, const FString& PlayerId)
{
	TSharedRef<FTravelerPlayer> P = MakeShared<FTravelerPlayer>();
	P->DataId = PlayerId;
	const FTravelerValue* Data = Db.GetRecord(TEXT("player"), PlayerId);
	if (!Data)
	{
		UE_LOG(LogTravelerObjects, Error, TEXT("no player record %s"), *PlayerId);
	}
	if (const FTravelerValue* Name = Data ? Data->Find(TEXT("name")) : nullptr; Name && Name->IsString())
	{
		P->Name = Name->AsString();
	}

	// CharaProps.sk status properties and their defaults.
	FTravelerValue DefaultJobs = FTravelerValue::MakeArray();
	DefaultJobs.AsArray().Add(FTravelerValue::MakeString(TEXT("J000")));
	FTravelerValue DefaultEquips = FTravelerValue::MakeArray();
	DefaultEquips.AsArray().Add(FTravelerValue());
	const FTravelerValue Zero = FTravelerValue::MakeInt(0);

	ConvertDataIds(FieldOr(Data, TEXT("jobs"), DefaultJobs), PlayerId, TEXT("jobs"), P->Jobs);
	ConvertDataIds(FieldOr(Data, TEXT("equips"), DefaultEquips), PlayerId, TEXT("equips"), P->Equips);
	const FTravelerValue& LockBits = FieldOr(Data, TEXT("eqlockbits"), Zero);
	const FTravelerValue& Formation = FieldOr(Data, TEXT("formation"), Zero);
	P->EqLockBits = LockBits.IsInt() ? LockBits.AsInt() : 0;
	P->Formation = Formation.IsInt() ? Formation.AsInt() : 0;
	if (!LockBits.IsInt() || !Formation.IsInt())
	{
		UE_LOG(LogTravelerObjects, Error, TEXT("%s: eqlockbits/formation must be integers"), *PlayerId);
	}

	// equips.resize(length(type.eqslot)); jobs.resize(length(type.jobslot)): pad with null or truncate.
	P->Equips.SetNum(TypeListLength(Db, TEXT("eqslot")));
	P->Jobs.SetNum(TypeListLength(Db, TEXT("jobslot")));
	// ownjobs = jobs.filter(@(v) v)
	for (const TSharedPtr<FTravelerJob>& Job : P->Jobs)
	{
		if (Job)
		{
			P->OwnJobs.Add(Job);
		}
	}
	return P;
}

// ---------------------------------------------------------------------------------------------- FTravelerDiscoverMap

void FTravelerDiscoverMap::Discover(const FString& Id, int64 Num)
{
	// local v = map[id] || (map[id] <- { num=0, }); v.num += num;
	TMap<FString, int64>& Record = Records.FindOrAdd(Id);
	Record.FindOrAdd(TEXT("num")) += Num;
}

void FTravelerDiscoverMap::CountUp(const FString& Id, const FString& Field, int64 Num)
{
	// local v = map[id] || (map[id] <- { num=1, }); if( !v[fid]){ v[fid] <- num; }else{ v[fid] += num; }
	TMap<FString, int64>* Record = Records.Find(Id);
	if (!Record)
	{
		Record = &Records.Add(Id);
		Record->Add(TEXT("num"), 1);
	}
	int64& Value = Record->FindOrAdd(Field);
	Value = (Value == 0) ? Num : Value + Num;
}

int64 FTravelerDiscoverMap::Get(const FString& Id, const FString& Field) const
{
	const TMap<FString, int64>* Record = Records.Find(Id);
	const int64* V = Record ? Record->Find(Field) : nullptr;
	return V ? *V : 0;
}
