#pragma once

#include "CoreMinimal.h"

/**
 * A dynamically typed value with the same kinds as the original game's Squirrel values.
 *
 * Integers and floats are kept apart (Squirrel's 3 and 3.0 behave differently, e.g. in division), which is why the
 * game data is read with FTravelerJson rather than Unreal's FJsonValue (that stores every number as a double).
 * Arrays and tables are shared by reference, as in Squirrel: copying an FTravelerValue copies the reference.
 */
struct ROKUGANTRAVELER_API FTravelerValue
{
	enum class EKind : uint8
	{
		Null,
		Bool,
		Int,
		Float,
		String,
		Array,
		Table,
	};

	using FArray = TArray<FTravelerValue>;
	/** Keys keep the order they were read or added in (TMap without removals preserves insertion order). */
	using FTable = TMap<FString, FTravelerValue>;

	FTravelerValue() = default;

	static FTravelerValue MakeBool(bool bValue);
	static FTravelerValue MakeInt(int64 Value);
	static FTravelerValue MakeFloat(double Value);
	static FTravelerValue MakeString(FString Value);
	static FTravelerValue MakeArray();
	static FTravelerValue MakeTable();

	EKind GetKind() const { return Kind; }
	bool IsNull() const { return Kind == EKind::Null; }
	bool IsBool() const { return Kind == EKind::Bool; }
	bool IsInt() const { return Kind == EKind::Int; }
	bool IsFloat() const { return Kind == EKind::Float; }
	bool IsNumber() const { return Kind == EKind::Int || Kind == EKind::Float; }
	bool IsString() const { return Kind == EKind::String; }
	bool IsArray() const { return Kind == EKind::Array; }
	bool IsTable() const { return Kind == EKind::Table; }

	/** The stored value. Each asserts the kind matches (ensure + a zero value in shipping builds). */
	bool AsBool() const;
	int64 AsInt() const;
	double AsFloat() const;
	/** An Int or Float as double. */
	double AsNumber() const;
	const FString& AsString() const;
	FArray& AsArray() const;
	FTable& AsTable() const;

	/** Table field lookup; nullptr if this isn't a table or the key is absent. */
	const FTravelerValue* Find(const FString& Key) const;

	/** Squirrel truthiness: null, false, 0 and 0.0 are false; everything else (including "") is true. */
	bool IsTruthy() const;

	/** Same kind and same value; arrays and tables compare by identity, as Squirrel's == does. */
	bool IdenticalTo(const FTravelerValue& Other) const;

	/** A short debug rendering (not JSON). */
	FString ToDebugString() const;

	static const TCHAR* KindName(EKind InKind);

private:
	EKind Kind = EKind::Null;
	bool bBool = false;
	int64 Int = 0;
	double Float = 0.0;
	FString String;
	TSharedPtr<FArray> Array;
	TSharedPtr<FTable> Table;
};

/** A strict RFC 8259 JSON reader producing FTravelerValue, keeping integers and floats distinct. */
struct ROKUGANTRAVELER_API FTravelerJson
{
	/** Parse Text. On failure returns false and sets OutError to a message with the line and column. */
	static bool Parse(const FString& Text, FTravelerValue& OutValue, FString& OutError);

	/** Load a UTF-8 file and parse it. */
	static bool ParseFile(const FString& Path, FTravelerValue& OutValue, FString& OutError);
};
