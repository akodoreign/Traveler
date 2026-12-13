#pragma once

#include "CoreMinimal.h"

class FTravelerDatabase;

/**
 * Ports of the game-object classes in src/rpg/RPGObjects.sk. Like the originals, items, jobs and players are
 * reference objects (TSharedPtr): an item in the bag and the same item found by search are the same object.
 */

/** RPGItem: an item, weapon or armour instance. */
struct ROKUGANTRAVELER_API FTravelerItem
{
	FString DataId;
	/** Stack count (stackable items). */
	int64 Num = 1;
	/** Upgrade level; setLV clamps it to 1..data.MAXLV (MAXLV missing counts as 1). */
	int64 LV = 1;
	/** Random seed for equipment-specific stats (0 in shops, so they show the minimum). */
	int64 Seed = 0;

	/** RPGItem.setLV. */
	void SetLV(const FTravelerDatabase& Db, int64 InLV);

	/** `clone item`: a separate object with the same fields. */
	TSharedRef<FTravelerItem> Clone() const { return MakeShared<FTravelerItem>(*this); }
};

/** RPGJob: a job a character owns. */
struct ROKUGANTRAVELER_API FTravelerJob
{
	FString DataId;
	int64 JobLV = 1;
	int64 Jxp = 0;
};

/**
 * RPGPlayer, status properties only (jobs, equips, eqlockbits, formation, name). Level, experience and every
 * score (MAXHP, PATK, ...) come from the option and curve systems, ported with battle.
 */
struct ROKUGANTRAVELER_API FTravelerPlayer
{
	FString DataId;
	FString Name;
	/** type.eqslot entries long; empty slots are null. */
	TArray<TSharedPtr<FTravelerItem>> Equips;
	/** type.jobslot entries long; empty slots are null. */
	TArray<TSharedPtr<FTravelerJob>> Jobs;
	/** Every job the character has, equipped or not; shares objects with Jobs. */
	TArray<TSharedPtr<FTravelerJob>> OwnJobs;
	int64 EqLockBits = 0;
	int64 Formation = 0;

	/** RPGPlayer.setDataID, status part: fill from player.json with CharaProps defaults, then size to the slot types. */
	static TSharedRef<FTravelerPlayer> Create(const FTravelerDatabase& Db, const FString& PlayerId);
};

/** DiscoverMap: per data id, a record {num, other counters such as "defeat"}. */
class ROKUGANTRAVELER_API FTravelerDiscoverMap
{
public:
	/** discover(id, num): add to num, creating the record with num = 0 first. */
	void Discover(const FString& Id, int64 Num = 1);
	/** countup(id, field, num): add to a field; an unknown id is created as discovered (num = 1). */
	void CountUp(const FString& Id, const FString& Field, int64 Num = 1);
	/** A field's value (0 if the id or field is missing). "num" is the discovery count. */
	int64 Get(const FString& Id, const FString& Field) const;
	bool Contains(const FString& Id) const { return Records.Contains(Id); }
	void Reset() { Records.Reset(); }

private:
	TMap<FString, TMap<FString, int64>> Records;
};
