#include "Core/TravelerValue.h"

#include "Misc/FileHelper.h"

// ---------------------------------------------------------------------------------------------- FTravelerValue

FTravelerValue FTravelerValue::MakeBool(bool bValue)
{
	FTravelerValue V;
	V.Kind = EKind::Bool;
	V.bBool = bValue;
	return V;
}

FTravelerValue FTravelerValue::MakeInt(int64 Value)
{
	FTravelerValue V;
	V.Kind = EKind::Int;
	V.Int = Value;
	return V;
}

FTravelerValue FTravelerValue::MakeFloat(double Value)
{
	FTravelerValue V;
	V.Kind = EKind::Float;
	V.Float = Value;
	return V;
}

FTravelerValue FTravelerValue::MakeString(FString Value)
{
	FTravelerValue V;
	V.Kind = EKind::String;
	V.String = MoveTemp(Value);
	return V;
}

FTravelerValue FTravelerValue::MakeArray()
{
	FTravelerValue V;
	V.Kind = EKind::Array;
	V.Array = MakeShared<FArray>();
	return V;
}

FTravelerValue FTravelerValue::MakeTable()
{
	FTravelerValue V;
	V.Kind = EKind::Table;
	V.Table = MakeShared<FTable>();
	return V;
}

bool FTravelerValue::AsBool() const
{
	ensureMsgf(Kind == EKind::Bool, TEXT("AsBool on a %s"), KindName(Kind));
	return Kind == EKind::Bool ? bBool : false;
}

int64 FTravelerValue::AsInt() const
{
	ensureMsgf(Kind == EKind::Int, TEXT("AsInt on a %s"), KindName(Kind));
	return Kind == EKind::Int ? Int : 0;
}

double FTravelerValue::AsFloat() const
{
	ensureMsgf(Kind == EKind::Float, TEXT("AsFloat on a %s"), KindName(Kind));
	return Kind == EKind::Float ? Float : 0.0;
}

double FTravelerValue::AsNumber() const
{
	ensureMsgf(IsNumber(), TEXT("AsNumber on a %s"), KindName(Kind));
	return Kind == EKind::Int ? static_cast<double>(Int) : (Kind == EKind::Float ? Float : 0.0);
}

const FString& FTravelerValue::AsString() const
{
	static const FString Empty;
	ensureMsgf(Kind == EKind::String, TEXT("AsString on a %s"), KindName(Kind));
	return Kind == EKind::String ? String : Empty;
}

FTravelerValue::FArray& FTravelerValue::AsArray() const
{
	static FArray Empty;
	ensureMsgf(Kind == EKind::Array, TEXT("AsArray on a %s"), KindName(Kind));
	if (Kind != EKind::Array)
	{
		Empty.Reset();
		return Empty;
	}
	return *Array;
}

FTravelerValue::FTable& FTravelerValue::AsTable() const
{
	static FTable Empty;
	ensureMsgf(Kind == EKind::Table, TEXT("AsTable on a %s"), KindName(Kind));
	if (Kind != EKind::Table)
	{
		Empty.Reset();
		return Empty;
	}
	return *Table;
}

const FTravelerValue* FTravelerValue::Find(const FString& Key) const
{
	return Kind == EKind::Table ? Table->Find(Key) : nullptr;
}

bool FTravelerValue::IsTruthy() const
{
	switch (Kind)
	{
	case EKind::Null:
		return false;
	case EKind::Bool:
		return bBool;
	case EKind::Int:
		return Int != 0;
	case EKind::Float:
		return Float != 0.0;
	default:
		return true;
	}
}

bool FTravelerValue::IdenticalTo(const FTravelerValue& Other) const
{
	if (Kind != Other.Kind)
	{
		return false;
	}
	switch (Kind)
	{
	case EKind::Null:
		return true;
	case EKind::Bool:
		return bBool == Other.bBool;
	case EKind::Int:
		return Int == Other.Int;
	case EKind::Float:
		return Float == Other.Float;
	case EKind::String:
		return String.Equals(Other.String, ESearchCase::CaseSensitive);
	case EKind::Array:
		return Array == Other.Array;
	case EKind::Table:
		return Table == Other.Table;
	}
	return false;
}

FString FTravelerValue::ToDebugString() const
{
	switch (Kind)
	{
	case EKind::Null:
		return TEXT("null");
	case EKind::Bool:
		return bBool ? TEXT("true") : TEXT("false");
	case EKind::Int:
		return LexToString(Int);
	case EKind::Float:
		return FString::Printf(TEXT("%.17g"), Float);
	case EKind::String:
		return FString::Printf(TEXT("\"%s\""), *String);
	case EKind::Array:
		return FString::Printf(TEXT("[array %d]"), Array->Num());
	case EKind::Table:
		return FString::Printf(TEXT("{table %d}"), Table->Num());
	}
	return TEXT("?");
}

const TCHAR* FTravelerValue::KindName(EKind InKind)
{
	switch (InKind)
	{
	case EKind::Null:
		return TEXT("null");
	case EKind::Bool:
		return TEXT("bool");
	case EKind::Int:
		return TEXT("integer");
	case EKind::Float:
		return TEXT("float");
	case EKind::String:
		return TEXT("string");
	case EKind::Array:
		return TEXT("array");
	case EKind::Table:
		return TEXT("table");
	}
	return TEXT("?");
}

// ---------------------------------------------------------------------------------------------- FTravelerJson

namespace
{
	/** JSON digits are ASCII only (FChar::IsDigit would accept other scripts' digits). */
	bool IsAsciiDigit(TCHAR C)
	{
		return C >= TEXT('0') && C <= TEXT('9');
	}

	/** Recursive-descent parser over a TCHAR buffer (UTF-16 on Windows). */
	class FParser
	{
	public:
		explicit FParser(const FString& InText)
			: Text(*InText), Length(InText.Len())
		{
		}

		bool ParseDocument(FTravelerValue& Out)
		{
			SkipWhitespace();
			if (!ParseValue(Out, 0))
			{
				return false;
			}
			SkipWhitespace();
			if (Pos != Length)
			{
				return Fail(TEXT("unexpected text after the JSON value"));
			}
			return true;
		}

		FString Error;

	private:
		static constexpr int32 MaxDepth = 512;

		const TCHAR* Text;
		int32 Length;
		int32 Pos = 0;

		bool Fail(const TCHAR* Message)
		{
			int32 Line = 1, Column = 1;
			for (int32 I = 0; I < Pos && I < Length; ++I)
			{
				if (Text[I] == TEXT('\n'))
				{
					++Line;
					Column = 1;
				}
				else
				{
					++Column;
				}
			}
			Error = FString::Printf(TEXT("%s at line %d, column %d"), Message, Line, Column);
			return false;
		}

		void SkipWhitespace()
		{
			while (Pos < Length)
			{
				const TCHAR C = Text[Pos];
				if (C == TEXT(' ') || C == TEXT('\t') || C == TEXT('\n') || C == TEXT('\r'))
				{
					++Pos;
				}
				else
				{
					break;
				}
			}
		}

		bool Literal(const TCHAR* Word)
		{
			const int32 N = FCString::Strlen(Word);
			if (Pos + N <= Length && FCString::Strncmp(Text + Pos, Word, N) == 0)
			{
				Pos += N;
				return true;
			}
			return false;
		}

		bool ParseValue(FTravelerValue& Out, int32 Depth)
		{
			if (Depth > MaxDepth)
			{
				return Fail(TEXT("nesting too deep"));
			}
			if (Pos >= Length)
			{
				return Fail(TEXT("unexpected end of input"));
			}
			const TCHAR C = Text[Pos];
			if (C == TEXT('{'))
			{
				return ParseObject(Out, Depth);
			}
			if (C == TEXT('['))
			{
				return ParseArray(Out, Depth);
			}
			if (C == TEXT('"'))
			{
				FString S;
				if (!ParseString(S))
				{
					return false;
				}
				Out = FTravelerValue::MakeString(MoveTemp(S));
				return true;
			}
			if (C == TEXT('-') || (C >= TEXT('0') && C <= TEXT('9')))
			{
				return ParseNumber(Out);
			}
			if (Literal(TEXT("true")))
			{
				Out = FTravelerValue::MakeBool(true);
				return true;
			}
			if (Literal(TEXT("false")))
			{
				Out = FTravelerValue::MakeBool(false);
				return true;
			}
			if (Literal(TEXT("null")))
			{
				Out = FTravelerValue();
				return true;
			}
			return Fail(TEXT("unexpected character"));
		}

		bool ParseObject(FTravelerValue& Out, int32 Depth)
		{
			++Pos; // {
			Out = FTravelerValue::MakeTable();
			FTravelerValue::FTable& Table = Out.AsTable();
			SkipWhitespace();
			if (Pos < Length && Text[Pos] == TEXT('}'))
			{
				++Pos;
				return true;
			}
			for (;;)
			{
				SkipWhitespace();
				if (Pos >= Length || Text[Pos] != TEXT('"'))
				{
					return Fail(TEXT("expected a string key"));
				}
				FString Key;
				if (!ParseString(Key))
				{
					return false;
				}
				SkipWhitespace();
				if (Pos >= Length || Text[Pos] != TEXT(':'))
				{
					return Fail(TEXT("expected ':'"));
				}
				++Pos;
				SkipWhitespace();
				FTravelerValue Item;
				if (!ParseValue(Item, Depth + 1))
				{
					return false;
				}
				// A repeated key keeps its first position and takes the last value, as Python's json does.
				Table.Add(MoveTemp(Key), MoveTemp(Item));
				SkipWhitespace();
				if (Pos < Length && Text[Pos] == TEXT(','))
				{
					++Pos;
					continue;
				}
				if (Pos < Length && Text[Pos] == TEXT('}'))
				{
					++Pos;
					return true;
				}
				return Fail(TEXT("expected ',' or '}'"));
			}
		}

		bool ParseArray(FTravelerValue& Out, int32 Depth)
		{
			++Pos; // [
			Out = FTravelerValue::MakeArray();
			FTravelerValue::FArray& Items = Out.AsArray();
			SkipWhitespace();
			if (Pos < Length && Text[Pos] == TEXT(']'))
			{
				++Pos;
				return true;
			}
			for (;;)
			{
				SkipWhitespace();
				FTravelerValue Item;
				if (!ParseValue(Item, Depth + 1))
				{
					return false;
				}
				Items.Add(MoveTemp(Item));
				SkipWhitespace();
				if (Pos < Length && Text[Pos] == TEXT(','))
				{
					++Pos;
					continue;
				}
				if (Pos < Length && Text[Pos] == TEXT(']'))
				{
					++Pos;
					return true;
				}
				return Fail(TEXT("expected ',' or ']'"));
			}
		}

		static int32 HexDigit(TCHAR C)
		{
			if (C >= TEXT('0') && C <= TEXT('9'))
			{
				return C - TEXT('0');
			}
			if (C >= TEXT('a') && C <= TEXT('f'))
			{
				return 10 + C - TEXT('a');
			}
			if (C >= TEXT('A') && C <= TEXT('F'))
			{
				return 10 + C - TEXT('A');
			}
			return -1;
		}

		bool ParseString(FString& Out)
		{
			++Pos; // opening quote
			Out.Reset();
			for (;;)
			{
				if (Pos >= Length)
				{
					return Fail(TEXT("unterminated string"));
				}
				const TCHAR C = Text[Pos++];
				if (C == TEXT('"'))
				{
					return true;
				}
				if (C < 0x20)
				{
					--Pos;
					return Fail(TEXT("control character in string"));
				}
				if (C != TEXT('\\'))
				{
					Out.AppendChar(C);
					continue;
				}
				if (Pos >= Length)
				{
					return Fail(TEXT("unterminated escape"));
				}
				const TCHAR E = Text[Pos++];
				switch (E)
				{
				case TEXT('"'):
					Out.AppendChar(TEXT('"'));
					break;
				case TEXT('\\'):
					Out.AppendChar(TEXT('\\'));
					break;
				case TEXT('/'):
					Out.AppendChar(TEXT('/'));
					break;
				case TEXT('b'):
					Out.AppendChar(TEXT('\b'));
					break;
				case TEXT('f'):
					Out.AppendChar(TEXT('\f'));
					break;
				case TEXT('n'):
					Out.AppendChar(TEXT('\n'));
					break;
				case TEXT('r'):
					Out.AppendChar(TEXT('\r'));
					break;
				case TEXT('t'):
					Out.AppendChar(TEXT('\t'));
					break;
				case TEXT('u'):
				{
					if (Pos + 4 > Length)
					{
						return Fail(TEXT("short \\u escape"));
					}
					int32 Code = 0;
					for (int32 I = 0; I < 4; ++I)
					{
						const int32 D = HexDigit(Text[Pos + I]);
						if (D < 0)
						{
							return Fail(TEXT("bad \\u escape"));
						}
						Code = Code * 16 + D;
					}
					Pos += 4;
					// UTF-16 code unit as is: surrogate pairs arrive as two escapes and land as a valid pair.
					Out.AppendChar(static_cast<TCHAR>(Code));
					break;
				}
				default:
					--Pos;
					return Fail(TEXT("bad escape"));
				}
			}
		}

		bool ParseNumber(FTravelerValue& Out)
		{
			const int32 Start = Pos;
			bool bFloat = false;
			if (Text[Pos] == TEXT('-'))
			{
				++Pos;
			}
			if (Pos >= Length)
			{
				return Fail(TEXT("bad number"));
			}
			if (Text[Pos] == TEXT('0'))
			{
				++Pos;
			}
			else if (Text[Pos] >= TEXT('1') && Text[Pos] <= TEXT('9'))
			{
				while (Pos < Length && IsAsciiDigit(Text[Pos]))
				{
					++Pos;
				}
			}
			else
			{
				return Fail(TEXT("bad number"));
			}
			if (Pos < Length && Text[Pos] == TEXT('.'))
			{
				bFloat = true;
				++Pos;
				if (Pos >= Length || !IsAsciiDigit(Text[Pos]))
				{
					return Fail(TEXT("bad fraction"));
				}
				while (Pos < Length && IsAsciiDigit(Text[Pos]))
				{
					++Pos;
				}
			}
			if (Pos < Length && (Text[Pos] == TEXT('e') || Text[Pos] == TEXT('E')))
			{
				bFloat = true;
				++Pos;
				if (Pos < Length && (Text[Pos] == TEXT('+') || Text[Pos] == TEXT('-')))
				{
					++Pos;
				}
				if (Pos >= Length || !IsAsciiDigit(Text[Pos]))
				{
					return Fail(TEXT("bad exponent"));
				}
				while (Pos < Length && IsAsciiDigit(Text[Pos]))
				{
					++Pos;
				}
			}
			const FString Token(Pos - Start, Text + Start);
			if (bFloat)
			{
				Out = FTravelerValue::MakeFloat(FCString::Atod(*Token));
				return true;
			}
			// Integer: accumulate with an overflow check so out-of-range values fail instead of wrapping.
			const bool bNegative = Token[0] == TEXT('-');
			uint64 Magnitude = 0;
			for (int32 I = bNegative ? 1 : 0; I < Token.Len(); ++I)
			{
				const uint64 Digit = static_cast<uint64>(Token[I] - TEXT('0'));
				if (Magnitude > (static_cast<uint64>(MAX_int64) + 1 - Digit) / 10)
				{
					Pos = Start;
					return Fail(TEXT("integer out of 64-bit range"));
				}
				Magnitude = Magnitude * 10 + Digit;
			}
			if (!bNegative && Magnitude > static_cast<uint64>(MAX_int64))
			{
				Pos = Start;
				return Fail(TEXT("integer out of 64-bit range"));
			}
			const int64 Value = bNegative ? static_cast<int64>(0 - Magnitude) : static_cast<int64>(Magnitude);
			Out = FTravelerValue::MakeInt(Value);
			return true;
		}
	};
}

bool FTravelerJson::Parse(const FString& Text, FTravelerValue& OutValue, FString& OutError)
{
	FParser Parser(Text);
	if (!Parser.ParseDocument(OutValue))
	{
		OutError = Parser.Error;
		OutValue = FTravelerValue();
		return false;
	}
	OutError.Reset();
	return true;
}

bool FTravelerJson::ParseFile(const FString& Path, FTravelerValue& OutValue, FString& OutError)
{
	FString Text;
	if (!FFileHelper::LoadFileToString(Text, *Path))
	{
		OutError = FString::Printf(TEXT("cannot read %s"), *Path);
		OutValue = FTravelerValue();
		return false;
	}
	if (!Parse(Text, OutValue, OutError))
	{
		OutError = FString::Printf(TEXT("%s: %s"), *Path, *OutError);
		return false;
	}
	return true;
}
