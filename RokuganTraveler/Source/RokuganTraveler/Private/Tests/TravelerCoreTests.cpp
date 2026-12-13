// Phase 1 tests: flags, money, party, inventory, equipment, new game and saving.
// Expected behaviour follows the original game (main, version 175): RPGState in src/rpg/RPGObjects.sk,
// memberOp in src/rpg/RPGEvent.sk and plugin/rokugan/RokuganParty.sk.

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Data/TravelerCharacterDefinition.h"
#include "Data/TravelerItemDefinition.h"
#include "Game/TravelerGameSubsystem.h"
#include "Game/TravelerSession.h"
#include "Kismet/GameplayStatics.h"

namespace TravelerCoreTests
{
	constexpr EAutomationTestFlags Flags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter;

	/** Test content, rooted for the life of the test. */
	struct FFixture
	{
		TArray<UObject*> Rooted;

		~FFixture()
		{
			for (UObject* Object : Rooted)
			{
				Object->RemoveFromRoot();
			}
		}

		template <typename T>
		T* Make(const TCHAR* Name)
		{
			T* Object = NewObject<T>(GetTransientPackage(), MakeUniqueObjectName(GetTransientPackage(), T::StaticClass(), FName(Name)));
			Object->AddToRoot();
			Rooted.Add(Object);
			return Object;
		}

		UTravelerItemDefinition* Item(const TCHAR* Name, int32 MaxStack = 99, ETravelerItemCategory Category = ETravelerItemCategory::Consumable)
		{
			UTravelerItemDefinition* Item = Make<UTravelerItemDefinition>(Name);
			Item->Category = Category;
			Item->MaxStack = MaxStack;
			return Item;
		}

		UTravelerItemDefinition* Gear(const TCHAR* Name, ETravelerEquipType Type)
		{
			UTravelerItemDefinition* Item = this->Item(Name, 1, ETravelerItemCategory::Equipment);
			Item->EquipType = Type;
			return Item;
		}

		UTravelerCharacterDefinition* Character(const TCHAR* Name)
		{
			return Make<UTravelerCharacterDefinition>(Name);
		}

		UTravelerSession* Session()
		{
			return Make<UTravelerSession>(TEXT("Session"));
		}

		/** A session whose party is the given characters, in order, with the cap raised to fit. */
		UTravelerSession* SessionWithParty(TArray<UTravelerCharacterDefinition*> Party)
		{
			UTravelerSession* S = Session();
			S->SetPartyCap(UTravelerSession::PartySlotCount);
			for (UTravelerCharacterDefinition* C : Party)
			{
				S->JoinParty(C);
			}
			return S;
		}
	};
}

using namespace TravelerCoreTests;

// ------------------------------------------------------------------------------------------------ flags and money

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerFlagsTest, "Traveler.Core.Flags", Flags)
bool FTravelerFlagsTest::RunTest(const FString& Parameters)
{
	FFixture F;
	UTravelerSession* S = F.Session();

	TestEqual(TEXT("unset flag reads 0"), S->GetFlag(TEXT("Story.Met")), 0);
	TestFalse(TEXT("unset flag isn't set"), S->IsFlagSet(TEXT("Story.Met")));
	S->SetFlag(TEXT("Story.Met"));
	TestEqual(TEXT("SetFlag defaults to 1"), S->GetFlag(TEXT("Story.Met")), 1);
	S->SetFlag(TEXT("Story.Count"), -7);
	TestEqual(TEXT("negative values are kept"), S->GetFlag(TEXT("Story.Count")), -7);
	TestEqual(TEXT("AddToFlag returns the sum"), S->AddToFlag(TEXT("Story.Count"), 10), 3);
	TestEqual(TEXT("AddToFlag on an unset flag starts from 0"), S->AddToFlag(TEXT("Story.New"), 2), 2);
	S->SetFlag(TEXT("Story.Max"), MAX_int32);
	TestEqual(TEXT("AddToFlag clamps instead of overflowing"), S->AddToFlag(TEXT("Story.Max"), 5), MAX_int32);
	S->SetFlag(TEXT("Story.Met"), 0);
	TestFalse(TEXT("setting 0 clears"), S->IsFlagSet(TEXT("Story.Met")));
	S->SetFlag(NAME_None, 5);
	TestEqual(TEXT("the None flag is never stored"), S->GetFlag(NAME_None), 0);

	FTravelerSessionSave Save;
	S->WriteSave(Save);
	TestFalse(TEXT("cleared flags aren't saved"), Save.Flags.Contains(TEXT("Story.Met")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerMoneyTest, "Traveler.Core.Money", Flags)
bool FTravelerMoneyTest::RunTest(const FString& Parameters)
{
	FFixture F;
	UTravelerSession* S = F.Session();

	TestEqual(TEXT("starts at 0"), S->GetMoney(), 0);
	TestEqual(TEXT("add"), S->AddMoney(250), 250);
	TestEqual(TEXT("can't go below 0"), S->AddMoney(-1000), 0);
	TestEqual(TEXT("capped at 99,999,999 (as the original)"), S->AddMoney(MAX_int32), UTravelerSession::MaxMoney);
	TestEqual(TEXT("cap still holds"), S->AddMoney(1), UTravelerSession::MaxMoney);
	S->AddMoney(-UTravelerSession::MaxMoney);
	S->AddMoney(100);
	TestFalse(TEXT("can't spend more than held"), S->SpendMoney(101));
	TestEqual(TEXT("failed spend changes nothing"), S->GetMoney(), 100);
	TestFalse(TEXT("negative spend refused"), S->SpendMoney(-5));
	TestTrue(TEXT("exact spend"), S->SpendMoney(100));
	TestEqual(TEXT("spent"), S->GetMoney(), 0);
	return true;
}

// ------------------------------------------------------------------------------------------------ party

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerPartyJoinTest, "Traveler.Core.Party.Join", Flags)
bool FTravelerPartyJoinTest::RunTest(const FString& Parameters)
{
	FFixture F;
	UTravelerSession* S = F.Session();
	UTravelerCharacterDefinition* Natsuko = F.Character(TEXT("Natsuko"));
	UTravelerCharacterDefinition* Rensei = F.Character(TEXT("Rensei"));
	UTravelerCharacterDefinition* Gendo = F.Character(TEXT("Gendo"));
	UTravelerCharacterDefinition* Shizue = F.Character(TEXT("Shizue"));
	UTravelerCharacterDefinition* Haruki = F.Character(TEXT("Haruki"));

	TestEqual(TEXT("default cap is 4"), S->GetPartyCap(), 4);
	TestEqual(TEXT("null can't join"), S->JoinParty(nullptr), ETravelerJoinResult::InvalidCharacter);
	TestEqual(TEXT("join"), S->JoinParty(Natsuko), ETravelerJoinResult::Joined);
	TestEqual(TEXT("first joiner leads"), S->GetLeader(), Natsuko);
	TestEqual(TEXT("joining twice"), S->JoinParty(Natsuko), ETravelerJoinResult::AlreadyInParty);
	S->JoinParty(Rensei);
	S->JoinParty(Gendo);
	S->JoinParty(Shizue);
	TestEqual(TEXT("fourth fills slot 3"), S->GetPartySlot(Shizue), 3);
	TestEqual(TEXT("a fifth is refused at cap 4"), S->JoinParty(Haruki), ETravelerJoinResult::PartyFull);
	TestFalse(TEXT("refused member isn't added"), S->IsInParty(Haruki));

	S->SetPartyCap(8);
	TestEqual(TEXT("finale cap admits a fifth"), S->JoinParty(Haruki), ETravelerJoinResult::Joined);
	TestEqual(TEXT("the fifth goes to the second row"), S->GetPartySlot(Haruki), 4);
	TestTrue(TEXT("slot 4 is second row"), UTravelerSession::IsSecondRowSlot(4));
	TestFalse(TEXT("slot 3 is front row"), UTravelerSession::IsSecondRowSlot(3));

	S->SetPartyCap(2);
	TestEqual(TEXT("lowering the cap keeps current members"), S->GetPartySize(), 5);
	TestEqual(TEXT("but nobody new joins"), S->JoinParty(F.Character(TEXT("Mitsue"))), ETravelerJoinResult::PartyFull);
	S->SetPartyCap(0);
	TestEqual(TEXT("cap is at least 1"), S->GetPartyCap(), 1);
	S->SetPartyCap(99);
	TestEqual(TEXT("cap is at most 8"), S->GetPartyCap(), 8);

	FTravelerCharacterState State;
	TestTrue(TEXT("joining creates the character's state"), S->GetCharacterState(Gendo, State));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerPartyLeaveTest, "Traveler.Core.Party.LeaveAndSwap", Flags)
bool FTravelerPartyLeaveTest::RunTest(const FString& Parameters)
{
	FFixture F;
	UTravelerCharacterDefinition* A = F.Character(TEXT("A"));
	UTravelerCharacterDefinition* B = F.Character(TEXT("B"));
	UTravelerCharacterDefinition* C = F.Character(TEXT("C"));
	UTravelerSession* S = F.SessionWithParty({A, B, C});

	TestFalse(TEXT("a non-member can't leave"), S->LeaveParty(F.Character(TEXT("D"))));
	TestTrue(TEXT("the leader leaves"), S->LeaveParty(A));
	TestEqual(TEXT("the first remaining member steps into slot 0"), S->GetLeader(), B);
	TestEqual(TEXT("and their old slot is freed"), S->GetMemberInSlot(1), static_cast<UTravelerCharacterDefinition*>(nullptr));
	TestEqual(TEXT("C stays put"), S->GetPartySlot(C), 2);

	FTravelerCharacterState State;
	TestTrue(TEXT("a member who leaves keeps their state"), S->GetCharacterState(A, State));
	TestEqual(TEXT("rejoining takes the first free slot"), S->JoinParty(A), ETravelerJoinResult::Joined);
	TestEqual(TEXT("which is slot 1"), S->GetPartySlot(A), 1);

	// Swaps (Rokugan.swapPartySlots).
	TestFalse(TEXT("swap from an empty slot"), S->SwapPartySlots(5, 0));
	TestFalse(TEXT("leader can't swap into an empty slot"), S->SwapPartySlots(0, 6));
	TestFalse(TEXT("same slot"), S->SwapPartySlots(1, 1));
	TestFalse(TEXT("out of range"), S->SwapPartySlots(1, 8));
	TestTrue(TEXT("member moves into an empty second-row slot"), S->SwapPartySlots(2, 6));
	TestEqual(TEXT("C now in slot 6"), S->GetPartySlot(C), 6);
	TestTrue(TEXT("a member swaps with the leader"), S->SwapPartySlots(6, 0));
	TestEqual(TEXT("C leads"), S->GetLeader(), C);
	TestEqual(TEXT("B moved to slot 6"), S->GetPartySlot(B), 6);

	TestTrue(TEXT("B leaves"), S->LeaveParty(B));
	TestTrue(TEXT("A leaves"), S->LeaveParty(A));
	TestFalse(TEXT("the last member can't leave"), S->LeaveParty(C));
	TestEqual(TEXT("so there's always a leader"), S->GetLeader(), C);
	TestEqual(TEXT("members list"), S->GetPartyMembers().Num(), 1);
	return true;
}

// ------------------------------------------------------------------------------------------------ inventory

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerInventoryTest, "Traveler.Core.Inventory", Flags)
bool FTravelerInventoryTest::RunTest(const FString& Parameters)
{
	FFixture F;
	UTravelerSession* S = F.Session();
	UTravelerItemDefinition* Rice = F.Item(TEXT("Rice"));
	UTravelerItemDefinition* Arrows = F.Item(TEXT("Arrows"), 10);
	UTravelerItemDefinition* Letter = F.Item(TEXT("Letter"), 1, ETravelerItemCategory::KeyItem);
	UTravelerItemDefinition* Katana = F.Gear(TEXT("Katana"), ETravelerEquipType::Katana);
	UTravelerItemDefinition* Costume = F.Gear(TEXT("Costume"), ETravelerEquipType::Clothes);
	Costume->bCanBeRemoved = false;

	TestEqual(TEXT("nothing added for 0"), S->AddItem(Rice, 0), 0);
	TestEqual(TEXT("nothing added for null"), S->AddItem(nullptr, 3), 0);
	TestEqual(TEXT("add 98"), S->AddItem(Rice, 98), 98);
	TestEqual(TEXT("only 1 more fits in a stack of 99; the rest is lost"), S->AddItem(Rice, 5), 1);
	TestEqual(TEXT("count 99"), S->CountItem(Rice), 99);
	TestEqual(TEXT("a full stack keeps nothing"), S->AddItem(Rice, 1), 0);
	TestEqual(TEXT("one stack per stackable item"), S->GetInventory().Num(), 1);
	TestEqual(TEXT("a large add is capped, not overflowed"), S->AddItem(Arrows, MAX_int32), 10);

	TestEqual(TEXT("gear: each copy is kept"), S->AddItem(Katana, 3), 3);
	TestEqual(TEXT("in its own entry"), S->GetInventoryInCategory(ETravelerItemCategory::Equipment).Num(), 3);
	TestEqual(TEXT("MaxStack is ignored for gear"), Katana->GetStackLimit(), 1);
	TestEqual(TEXT("a key item with stack 1"), S->AddItem(Letter, 2), 1);
	TestEqual(TEXT("key item page"), S->GetInventoryInCategory(ETravelerItemCategory::KeyItem).Num(), 1);

	TestFalse(TEXT("remove more than held"), S->RemoveItem(Rice, 100));
	TestEqual(TEXT("failed remove changes nothing"), S->CountItem(Rice), 99);
	TestFalse(TEXT("remove 0"), S->RemoveItem(Rice, 0));
	TestTrue(TEXT("remove some"), S->RemoveItem(Rice, 40));
	TestEqual(TEXT("left"), S->CountItem(Rice), 59);
	TestTrue(TEXT("remove the rest"), S->RemoveItem(Rice, 59));
	TestEqual(TEXT("an emptied stack is gone"), S->GetInventoryInCategory(ETravelerItemCategory::Consumable).Num(), 1);
	TestTrue(TEXT("remove two katana"), S->RemoveItem(Katana, 2));
	TestEqual(TEXT("one katana left"), S->CountItem(Katana), 1);

	S->AddItem(Costume, 1);
	TestFalse(TEXT("a costume can't be removed"), S->RemoveItem(Costume, 1));
	TestEqual(TEXT("still held"), S->CountItem(Costume), 1);
	return true;
}

// ------------------------------------------------------------------------------------------------ equipment

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerEquipmentTest, "Traveler.Core.Equipment", Flags)
bool FTravelerEquipmentTest::RunTest(const FString& Parameters)
{
	FFixture F;
	UTravelerCharacterDefinition* Natsuko = F.Character(TEXT("Natsuko"));
	UTravelerCharacterDefinition* Monk = F.Character(TEXT("Monk"));
	Monk->AllowedEquipTypes = {ETravelerEquipType::Bo, ETravelerEquipType::Clothes, ETravelerEquipType::Accessory};
	UTravelerItemDefinition* Katana = F.Gear(TEXT("Katana"), ETravelerEquipType::Katana);
	UTravelerItemDefinition* Yari = F.Gear(TEXT("Yari"), ETravelerEquipType::Yari);
	UTravelerItemDefinition* Helmet = F.Gear(TEXT("Helmet"), ETravelerEquipType::Helmet);
	UTravelerItemDefinition* Armour = F.Gear(TEXT("Armour"), ETravelerEquipType::HeavyArmour);
	UTravelerItemDefinition* Charm = F.Gear(TEXT("Charm"), ETravelerEquipType::Accessory);
	UTravelerItemDefinition* Ring = F.Gear(TEXT("Ring"), ETravelerEquipType::Accessory);
	UTravelerItemDefinition* Rope = F.Gear(TEXT("Rope"), ETravelerEquipType::Accessory);
	UTravelerItemDefinition* Rice = F.Item(TEXT("Rice"));
	Natsuko->StartingEquipment.Add(ETravelerEquipSlot::Weapon, Katana);

	UTravelerSession* S = F.SessionWithParty({Natsuko, Monk});

	TestEqual(TEXT("starting equipment applied on joining"), S->GetEquipped(Natsuko, ETravelerEquipSlot::Weapon), Katana);
	TestEqual(TEXT("owned count includes what's worn"), S->CountItem(Katana), 1);
	TestEqual(TEXT("unless asked not to"), S->CountItem(Katana, false), 0);

	TestEqual(TEXT("weapon slot"), S->GetSlotFor(Natsuko, Yari), ETravelerEquipSlot::Weapon);
	TestEqual(TEXT("head slot"), S->GetSlotFor(Natsuko, Helmet), ETravelerEquipSlot::Head);
	TestEqual(TEXT("body slot"), S->GetSlotFor(Natsuko, Armour), ETravelerEquipSlot::Body);
	TestEqual(TEXT("not equipment"), S->GetSlotFor(Natsuko, Rice), ETravelerEquipSlot::Count);
	TestEqual(TEXT("type not allowed"), S->GetSlotFor(Monk, Katana), ETravelerEquipSlot::Count);

	TestFalse(TEXT("can't equip what isn't in the inventory"), S->Equip(Natsuko, Yari));
	S->AddItem(Yari);
	TestTrue(TEXT("equip yari"), S->Equip(Natsuko, Yari));
	TestEqual(TEXT("yari worn"), S->GetEquipped(Natsuko, ETravelerEquipSlot::Weapon), Yari);
	TestEqual(TEXT("katana returned to the inventory"), S->CountItem(Katana, false), 1);
	TestEqual(TEXT("yari left the inventory"), S->CountItem(Yari, false), 0);

	S->AddItem(Katana);
	TestFalse(TEXT("monk can't wear a katana"), S->Equip(Monk, Katana));
	TestEqual(TEXT("refused equip leaves the inventory alone"), S->CountItem(Katana, false), 2);

	// Accessories: Accessory2 first, then Accessory1, then replace Accessory2 (RokuganLook getEquipableSlot).
	S->AddItem(Charm);
	S->AddItem(Ring);
	S->AddItem(Rope);
	TestEqual(TEXT("first accessory slot choice"), S->GetSlotFor(Natsuko, Charm), ETravelerEquipSlot::Accessory2);
	TestTrue(TEXT("equip charm"), S->Equip(Natsuko, Charm));
	TestEqual(TEXT("charm in Accessory2"), S->GetEquipped(Natsuko, ETravelerEquipSlot::Accessory2), Charm);
	TestTrue(TEXT("equip ring"), S->Equip(Natsuko, Ring));
	TestEqual(TEXT("ring in Accessory1"), S->GetEquipped(Natsuko, ETravelerEquipSlot::Accessory1), Ring);
	TestTrue(TEXT("equip rope"), S->Equip(Natsuko, Rope));
	TestEqual(TEXT("rope replaces Accessory2"), S->GetEquipped(Natsuko, ETravelerEquipSlot::Accessory2), Rope);
	TestEqual(TEXT("charm back in the inventory"), S->CountItem(Charm, false), 1);

	TestTrue(TEXT("unequip"), S->Unequip(Natsuko, ETravelerEquipSlot::Accessory1));
	TestEqual(TEXT("ring back"), S->CountItem(Ring, false), 1);
	TestFalse(TEXT("unequip an empty slot"), S->Unequip(Natsuko, ETravelerEquipSlot::Accessory1));
	TestFalse(TEXT("unequip an invalid slot"), S->Unequip(Natsuko, ETravelerEquipSlot::Count));

	// A costume can't be thrown away but can still be worn.
	UTravelerItemDefinition* Costume = F.Gear(TEXT("Costume"), ETravelerEquipType::Clothes);
	Costume->bCanBeRemoved = false;
	S->AddItem(Costume);
	TestTrue(TEXT("monk wears the costume"), S->Equip(Monk, Costume));
	TestEqual(TEXT("costume worn"), S->GetEquipped(Monk, ETravelerEquipSlot::Body), Costume);

	// Worn items only count for party members.
	S->LeaveParty(Monk);
	TestEqual(TEXT("an absent member's gear isn't counted"), S->CountItem(Costume), 0);
	return true;
}

// ------------------------------------------------------------------------------------------------ new game

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerNewGameTest, "Traveler.Core.NewGame", Flags)
bool FTravelerNewGameTest::RunTest(const FString& Parameters)
{
	FFixture F;
	UTravelerCharacterDefinition* Natsuko = F.Character(TEXT("Natsuko"));
	UTravelerItemDefinition* Katana = F.Gear(TEXT("Katana"), ETravelerEquipType::Katana);
	UTravelerItemDefinition* Rice = F.Item(TEXT("Rice"));
	Natsuko->StartingEquipment.Add(ETravelerEquipSlot::Weapon, Katana);
	Natsuko->StartLevel = 3;

	UTravelerNewGameDefinition* Def = F.Make<UTravelerNewGameDefinition>(TEXT("NewGame"));
	Def->StartingParty = {Natsuko};
	Def->StartingItems.Add(Rice, 5);

	UTravelerSession* S = F.Session();
	S->SetFlag(TEXT("Leftover"));
	TArray<FString> Errors;
	TestTrue(TEXT("valid new game starts"), S->StartNewGame(Def, Errors));
	TestEqual(TEXT("no errors"), Errors.Num(), 0);
	TestEqual(TEXT("leader"), S->GetLeader(), Natsuko);
	TestEqual(TEXT("money 100, as main's inimoney"), S->GetMoney(), 100);
	TestEqual(TEXT("items"), S->CountItem(Rice), 5);
	TestEqual(TEXT("cap 4"), S->GetPartyCap(), 4);
	TestFalse(TEXT("old flags cleared"), S->IsFlagSet(TEXT("Leftover")));
	FTravelerCharacterState State;
	S->GetCharacterState(Natsuko, State);
	TestEqual(TEXT("start level"), State.Level, 3);
	TestEqual(TEXT("starting weapon"), S->GetEquipped(Natsuko, ETravelerEquipSlot::Weapon), Katana);

	// Invalid definitions are refused and leave an empty session.
	Errors.Reset();
	TestFalse(TEXT("null definition"), S->StartNewGame(nullptr, Errors));
	TestEqual(TEXT("one error"), Errors.Num(), 1);

	UTravelerNewGameDefinition* Bad = F.Make<UTravelerNewGameDefinition>(TEXT("Bad"));
	UTravelerCharacterDefinition* Wrong = F.Character(TEXT("Wrong"));
	Wrong->StartingEquipment.Add(ETravelerEquipSlot::Head, Katana);
	Bad->StartingParty = {Wrong, Wrong, nullptr};
	Bad->StartingItems.Add(Rice, 500);
	Errors.Reset();
	TestFalse(TEXT("bad definition refused"), S->StartNewGame(Bad, Errors));
	TestEqual(TEXT("misfit gear, duplicate member, null member and stack overflow all reported"), Errors.Num(), 4);
	TestEqual(TEXT("session left empty"), S->GetPartySize(), 0);
	TestEqual(TEXT("no money"), S->GetMoney(), 0);
	TestEqual(TEXT("no items"), S->GetInventory().Num(), 0);

	UTravelerNewGameDefinition* Empty = F.Make<UTravelerNewGameDefinition>(TEXT("Empty"));
	Errors.Reset();
	TestFalse(TEXT("an empty party is refused"), S->StartNewGame(Empty, Errors));
	return true;
}

// ------------------------------------------------------------------------------------------------ saving

namespace TravelerCoreTests
{
	/** A save run through the real serializer, as written to disk. */
	UTravelerSaveGame* RoundTrip(FAutomationTestBase& Test, const UTravelerSession& Session)
	{
		TArray<uint8> Bytes;
		Test.TestTrue(TEXT("serializes"), UGameplayStatics::SaveGameToMemory(UTravelerGameSubsystem::MakeSave(Session), Bytes));
		Test.TestTrue(TEXT("serialized bytes"), Bytes.Num() > 0);
		return Cast<UTravelerSaveGame>(UGameplayStatics::LoadGameFromMemory(Bytes));
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerSaveTest, "Traveler.Core.Save.RoundTrip", Flags)
bool FTravelerSaveTest::RunTest(const FString& Parameters)
{
	FFixture F;
	UTravelerCharacterDefinition* A = F.Character(TEXT("A"));
	UTravelerCharacterDefinition* B = F.Character(TEXT("B"));
	UTravelerCharacterDefinition* C = F.Character(TEXT("C"));
	UTravelerItemDefinition* Katana = F.Gear(TEXT("Katana"), ETravelerEquipType::Katana);
	UTravelerItemDefinition* Charm = F.Gear(TEXT("Charm"), ETravelerEquipType::Accessory);
	UTravelerItemDefinition* Rice = F.Item(TEXT("Rice"));
	UTravelerItemDefinition* Letter = F.Item(TEXT("Letter"), 1, ETravelerItemCategory::KeyItem);

	UTravelerSession* S = F.SessionWithParty({A, B, C});
	S->SetPartyCap(5);
	S->SwapPartySlots(2, 5);
	S->LeaveParty(B);
	S->SetFlag(TEXT("Story.Chapter"), 2);
	S->SetFlag(TEXT("Story.Negative"), -4);
	S->AddMoney(1234);
	S->AddItem(Rice, 42);
	S->AddItem(Letter);
	S->AddItem(Katana, 2);
	S->AddItem(Charm);
	S->Equip(A, Katana);
	S->Equip(A, Charm);
	S->FindOrAddCharacter(B)->Level = 7;
	S->FindOrAddCharacter(B)->Experience = 5000000000LL;

	UTravelerSaveGame* Save = RoundTrip(*this, *S);
	if (!TestNotNull(TEXT("save loads back"), Save))
	{
		return false;
	}
	TestEqual(TEXT("version"), Save->Version, UTravelerSaveGame::CurrentVersion);

	UTravelerSession* L = F.Session();
	TArray<FString> Errors;
	TestTrue(TEXT("applies"), UTravelerGameSubsystem::ApplySave(Save, *L, Errors));
	for (const FString& E : Errors)
	{
		AddError(E);
	}

	TestEqual(TEXT("flag"), L->GetFlag(TEXT("Story.Chapter")), 2);
	TestEqual(TEXT("negative flag"), L->GetFlag(TEXT("Story.Negative")), -4);
	TestEqual(TEXT("money"), L->GetMoney(), 1234);
	TestEqual(TEXT("cap"), L->GetPartyCap(), 5);
	for (int32 Slot = 0; Slot < UTravelerSession::PartySlotCount; ++Slot)
	{
		TestEqual(FString::Printf(TEXT("party slot %d"), Slot), L->GetMemberInSlot(Slot), S->GetMemberInSlot(Slot));
	}
	TestEqual(TEXT("C kept second-row slot 5"), L->GetPartySlot(C), 5);
	FTravelerCharacterState State;
	TestTrue(TEXT("B, out of the party, is still known"), L->GetCharacterState(B, State));
	TestEqual(TEXT("B level"), State.Level, 7);
	TestEqual(TEXT("B experience beyond 32 bits"), State.Experience, 5000000000LL);
	TestEqual(TEXT("weapon"), L->GetEquipped(A, ETravelerEquipSlot::Weapon), Katana);
	TestEqual(TEXT("accessory"), L->GetEquipped(A, ETravelerEquipSlot::Accessory2), Charm);
	TestEqual(TEXT("rice"), L->CountItem(Rice), 42);
	TestEqual(TEXT("letter"), L->CountItem(Letter), 1);
	TestEqual(TEXT("spare katana"), L->CountItem(Katana, false), 1);
	TestEqual(TEXT("inventory entries in order"), L->GetInventory().Num(), S->GetInventory().Num());
	for (int32 i = 0; i < FMath::Min(L->GetInventory().Num(), S->GetInventory().Num()); ++i)
	{
		TestEqual(FString::Printf(TEXT("entry %d"), i), L->GetInventory()[i].Item.Get(), S->GetInventory()[i].Item.Get());
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerSaveRejectTest, "Traveler.Core.Save.Rejects", Flags)
bool FTravelerSaveRejectTest::RunTest(const FString& Parameters)
{
	FFixture F;
	UTravelerCharacterDefinition* A = F.Character(TEXT("A"));
	UTravelerItemDefinition* Rice = F.Item(TEXT("Rice"));
	UTravelerSession* S = F.SessionWithParty({A});
	S->AddItem(Rice, 3);
	S->AddMoney(50);

	UTravelerSession* Target = F.SessionWithParty({F.Character(TEXT("Existing"))});
	Target->AddMoney(9);
	auto Unchanged = [&](const TCHAR* What)
	{
		TestEqual(FString::Printf(TEXT("%s: money unchanged"), What), Target->GetMoney(), 9);
		TestEqual(FString::Printf(TEXT("%s: party unchanged"), What), Target->GetPartySize(), 1);
	};

	TArray<FString> Errors;
	TestFalse(TEXT("null save"), UTravelerGameSubsystem::ApplySave(nullptr, *Target, Errors));

	UTravelerSaveGame* Old = UTravelerGameSubsystem::MakeSave(*S);
	Old->Version = 99;
	Errors.Reset();
	TestFalse(TEXT("unknown version"), UTravelerGameSubsystem::ApplySave(Old, *Target, Errors));
	Unchanged(TEXT("version"));

	UTravelerSaveGame* Missing = UTravelerGameSubsystem::MakeSave(*S);
	Missing->Session.Inventory[0].Item = FSoftObjectPath(TEXT("/Game/Nowhere/NoSuchItem.NoSuchItem"));
	Errors.Reset();
	TestFalse(TEXT("missing item asset"), UTravelerGameSubsystem::ApplySave(Missing, *Target, Errors));
	TestEqual(TEXT("one error"), Errors.Num(), 1);
	Unchanged(TEXT("missing item"));

	UTravelerSaveGame* WrongType = UTravelerGameSubsystem::MakeSave(*S);
	WrongType->Session.PartySlots[0] = FSoftObjectPath(Rice);
	Errors.Reset();
	TestFalse(TEXT("an item where a character belongs"), UTravelerGameSubsystem::ApplySave(WrongType, *Target, Errors));
	Unchanged(TEXT("wrong type"));

	UTravelerSaveGame* NoParty = UTravelerGameSubsystem::MakeSave(*S);
	NoParty->Session.PartySlots.Init(FSoftObjectPath(), UTravelerSession::PartySlotCount);
	Errors.Reset();
	TestFalse(TEXT("empty party"), UTravelerGameSubsystem::ApplySave(NoParty, *Target, Errors));
	Unchanged(TEXT("empty party"));

	UTravelerSaveGame* Short = UTravelerGameSubsystem::MakeSave(*S);
	Short->Session.PartySlots.SetNum(3);
	Errors.Reset();
	TestFalse(TEXT("wrong slot count"), UTravelerGameSubsystem::ApplySave(Short, *Target, Errors));
	Unchanged(TEXT("slot count"));

	UTravelerSaveGame* Gap = UTravelerGameSubsystem::MakeSave(*S);
	Swap(Gap->Session.PartySlots[0], Gap->Session.PartySlots[3]);
	Errors.Reset();
	TestTrue(TEXT("an empty leader slot is repaired"), UTravelerGameSubsystem::ApplySave(Gap, *Target, Errors));
	TestEqual(TEXT("leader restored to slot 0"), Target->GetLeader(), A);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerSaveSlotTest, "Traveler.Core.Save.Slot", Flags)
bool FTravelerSaveSlotTest::RunTest(const FString& Parameters)
{
	FFixture F;
	UTravelerSession* S = F.SessionWithParty({F.Character(TEXT("A"))});
	S->AddMoney(777);
	// A fresh name each run, so test runs that overlap (two editors on one project) can't see each other's slot.
	const FString Slot = FString::Printf(TEXT("TravelerAutomationTest_%s"), *FGuid::NewGuid().ToString(EGuidFormats::Digits));

	TestFalse(TEXT("no slot yet"), UTravelerGameSubsystem::DoesSaveExist(Slot));
	TestTrue(TEXT("writes"), UGameplayStatics::SaveGameToSlot(UTravelerGameSubsystem::MakeSave(*S), Slot, 0));
	TestTrue(TEXT("exists"), UTravelerGameSubsystem::DoesSaveExist(Slot));
	UTravelerSession* L = F.Session();
	TArray<FString> Errors;
	TestTrue(TEXT("reads"), UTravelerGameSubsystem::ApplySave(Cast<UTravelerSaveGame>(UGameplayStatics::LoadGameFromSlot(Slot, 0)), *L, Errors));
	TestEqual(TEXT("money from disk"), L->GetMoney(), 777);
	UGameplayStatics::DeleteGameInSlot(Slot, 0);
	TestFalse(TEXT("cleaned up"), UTravelerGameSubsystem::DoesSaveExist(Slot));
	return true;
}

#endif
