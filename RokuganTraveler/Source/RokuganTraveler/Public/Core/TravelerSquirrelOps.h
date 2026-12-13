#pragma once

#include "CoreMinimal.h"
#include "Core/TravelerValue.h"

/**
 * Squirrel's operator semantics on FTravelerValue, for the parts of the event system that the original compiles to
 * Squirrel code (cmd_compute's `LVAR op= value`, valcmp's comparisons).
 *
 * Every function returns false and sets OutError where Squirrel raises an error (e.g. `true + 1`, `1 / 0`,
 * `"a" < 1`). Verified against Squirrel 3.2's sqvm.cpp (ARITH_OP, _ARITH_NOZERO, IsEqual, ObjCmp, ToString, StringCat):
 *  - int op int stays int (division and modulo truncate toward zero; integer / or % by 0 is an error);
 *    a float on either side makes a float (float division by 0 gives inf/nan, no error);
 *  - `+` with a string on either side concatenates both operands' string forms; other kinds are errors;
 *  - `==` compares numbers by value across int/float, other kinds by kind and value (arrays/tables by identity);
 *  - ordering: numbers by value, strings by code unit, null below everything, same-kind others by identity
 *    (false < true for bools); any other mix is an error.
 * Integers are 64-bit here. RPG-Cobo's Squirrel may use 32-bit integers and floats (it has a separate long()),
 * which only matters at extreme values the game data never reaches.
 */
struct ROKUGANTRAVELER_API FTravelerSquirrelOps
{
	enum class EArith : uint8 { Add, Sub, Mul, Div, Mod };

	static bool Arith(EArith Op, const FTravelerValue& A, const FTravelerValue& B, FTravelerValue& Out, FString& OutError);

	/** `a == b` (never an error). */
	static bool Equals(const FTravelerValue& A, const FTravelerValue& B);

	/** Three-way comparison for <, <=, >, >=; false (with OutError) where Squirrel can't compare the kinds. */
	static bool Compare(const FTravelerValue& A, const FTravelerValue& B, int32& OutOrder, FString& OutError);

	/** Squirrel's ToString for the scalar kinds: ints in decimal, floats with %g, "true"/"false", "null". */
	static FString ToSquirrelString(const FTravelerValue& V);
};
