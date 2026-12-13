#include "Data/TravelerDatabase.h"

#include "HAL/FileManager.h"
#include "Misc/Paths.h"

FString FTravelerDatabase::DefaultDataDir()
{
	return FPaths::Combine(FPaths::ProjectContentDir(), TEXT("GameData"));
}

bool FTravelerDatabase::LoadAll(const FString& DataDir, TArray<FString>& OutErrors)
{
	Tables.Reset();
	TArray<FString> Files;
	IFileManager::Get().FindFiles(Files, *FPaths::Combine(DataDir, TEXT("*.json")), true, false);
	Files.Sort();
	if (Files.Num() == 0)
	{
		OutErrors.Add(FString::Printf(TEXT("no game data in %s (run tools/sync_gamedata.py)"), *DataDir));
		return false;
	}
	bool bOk = true;
	for (const FString& File : Files)
	{
		if (File.StartsWith(TEXT("_")))
		{
			continue; // _sync.json: the sync stamp, not game data
		}
		FTravelerValue Value;
		FString Error;
		if (!FTravelerJson::ParseFile(FPaths::Combine(DataDir, File), Value, Error))
		{
			OutErrors.Add(Error);
			bOk = false;
			continue;
		}
		Tables.Add(FPaths::GetBaseFilename(File), MoveTemp(Value));
	}
	return bOk;
}

TArray<FString> FTravelerDatabase::GetTableNames() const
{
	TArray<FString> Names;
	Tables.GetKeys(Names);
	Names.Sort();
	return Names;
}

const FTravelerValue* FTravelerDatabase::GetTable(const FString& Table) const
{
	return Tables.Find(Table);
}

const FTravelerValue* FTravelerDatabase::GetRecord(const FString& Table, const FString& Id) const
{
	if (IsMetadataKey(Id))
	{
		return nullptr;
	}
	const FTravelerValue* T = Tables.Find(Table);
	return T ? T->Find(Id) : nullptr;
}

TArray<FString> FTravelerDatabase::GetRecordIds(const FString& Table) const
{
	TArray<FString> Ids;
	if (const FTravelerValue* T = Tables.Find(Table); T && T->IsTable())
	{
		for (const TPair<FString, FTravelerValue>& Pair : T->AsTable())
		{
			if (!IsMetadataKey(Pair.Key))
			{
				Ids.Add(Pair.Key);
			}
		}
	}
	return Ids;
}

FString FTravelerDatabase::GetDataType(const FString& DataId)
{
	// RPGData.typemap (src/rpg/RPGSystem.sk).
	static const TMap<TCHAR, FString> TypeMap = {
		{TEXT('P'), TEXT("player")}, {TEXT('E'), TEXT("enemy")}, {TEXT('I'), TEXT("item")},
		{TEXT('W'), TEXT("weapon")}, {TEXT('A'), TEXT("armor")}, {TEXT('J'), TEXT("job")},
		{TEXT('K'), TEXT("cond")}, {TEXT('S'), TEXT("skill")}, {TEXT('Q'), TEXT("quest")},
		{TEXT('M'), TEXT("map")}, {TEXT('X'), TEXT("macro")}, {TEXT('R'), TEXT("store")},
		{TEXT('N'), TEXT("point")},
	};
	if (DataId.Len() != 4)
	{
		return FString();
	}
	// ASCII-only checks, as the original's `alnums.contains` / `nums.contains` (FChar::IsDigit would accept other scripts' digits).
	auto IsAsciiDigit = [](TCHAR C) { return C >= TEXT('0') && C <= TEXT('9'); };
	const TCHAR C1 = DataId[1];
	const bool bAlnum = IsAsciiDigit(C1) || (C1 >= TEXT('a') && C1 <= TEXT('z'));
	if (!bAlnum || !IsAsciiDigit(DataId[2]) || !IsAsciiDigit(DataId[3]))
	{
		return FString();
	}
	const FString* Type = TypeMap.Find(DataId[0]);
	return Type ? *Type : FString();
}

const FTravelerValue* FTravelerDatabase::GetData(const FString& DataId) const
{
	const FString Type = GetDataType(DataId);
	return Type.IsEmpty() ? nullptr : GetRecord(Type, DataId);
}

int32 FTravelerDatabase::GetRecordCount(const FString& Table) const
{
	const FTravelerValue* T = Tables.Find(Table);
	if (!T)
	{
		return -1;
	}
	if (T->IsArray())
	{
		return T->AsArray().Num();
	}
	if (T->IsTable())
	{
		int32 N = 0;
		for (const TPair<FString, FTravelerValue>& Pair : T->AsTable())
		{
			N += IsMetadataKey(Pair.Key) ? 0 : 1;
		}
		return N;
	}
	return 0;
}
