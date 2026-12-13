#pragma once

#include "CoreMinimal.h"
#include "Core/TravelerValue.h"

/**
 * The original game's database, read unchanged from Content/GameData (synced from main by tools/sync_gamedata.py).
 *
 * Each top-level file is a table: enemy.json -> "enemy", map.json -> "map", and so on. A table is a JSON object of
 * records keyed by id ("E000", "M001"); keys starting with '_' (e.g. "_meta") are file metadata, not records.
 * rt_spells.json is a JSON array, kept as is.
 */
class ROKUGANTRAVELER_API FTravelerDatabase
{
public:
	/** The folder the game data is read from: <Project>/Content/GameData. */
	static FString DefaultDataDir();

	/** Read every *.json file directly in DataDir. Returns false and fills OutErrors if any file fails. */
	bool LoadAll(const FString& DataDir, TArray<FString>& OutErrors);

	bool IsLoaded() const { return Tables.Num() > 0; }

	/** Add or replace a whole table (tests and tools build small databases this way). */
	void SetTable(const FString& Name, FTravelerValue Value) { Tables.Add(Name, MoveTemp(Value)); }

	/** Table names that were loaded, sorted. */
	TArray<FString> GetTableNames() const;

	/** The whole file's value, or nullptr. */
	const FTravelerValue* GetTable(const FString& Table) const;

	/** One record (nullptr if the table or id is missing, or the id is a '_' metadata key). */
	const FTravelerValue* GetRecord(const FString& Table, const FString& Id) const;

	/** Record ids in file order, excluding '_' metadata keys. Empty for array tables. */
	TArray<FString> GetRecordIds(const FString& Table) const;

	/** Number of records, excluding '_' metadata keys; for an array table, its length. -1 if the table is missing. */
	int32 GetRecordCount(const FString& Table) const;

	static bool IsMetadataKey(const FString& Key) { return Key.StartsWith(TEXT("_")); }

	/**
	 * Port of RPGData.getDataType: the table a data id belongs to ("I010" -> "item"), or an empty string.
	 * A data id is exactly 4 characters: a type letter, then 0-9/a-z, then two digits.
	 */
	static FString GetDataType(const FString& DataId);

	/** Port of RPGData.getData (::rpgdata[id]): the record for any data id, or nullptr. */
	const FTravelerValue* GetData(const FString& DataId) const;

private:
	TMap<FString, FTravelerValue> Tables;
};
