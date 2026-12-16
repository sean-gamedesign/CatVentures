// CatPowerCord.cpp — see the header for the model.

#include "CatPowerCord.h"
#include "CatBase.h"
#include "CatPropSyncComponent.h"
#include "CatVenturesLog.h"
#include "CableComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GeometryCollection/GeometryCollectionComponent.h"
#include "GeometryCollection/GeometryCollectionObject.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Net/UnrealNetwork.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
	// GC_Cylinder is centred, 100 tall at scale 1 (Docs/tooling.md) — the plug's half length before scale.
	constexpr float PlugHalfLengthAtUnitScale = 50.0f;

	// The engine's BasicShapeMaterial exposes a "Color" vector parameter; tinting an MID of it is
	// how the graybox gets its colours without new material assets. Runtime only (BeginPlay) — an
	// MID made in OnConstruction would be saved into the level as an override material.
	UMaterialInstanceDynamic* Tint(UStaticMeshComponent* Mesh, const FLinearColor& Color)
	{
		UMaterialInstanceDynamic* MID = Mesh ? Mesh->CreateDynamicMaterialInstance(0) : nullptr;
		if (MID)
		{
			MID->SetVectorParameterValue(TEXT("Color"), Color);
		}
		return MID;
	}

	const TCHAR* RoleTag(const AActor* Actor)
	{
		return Actor->HasAuthority() ? TEXT("SRV") : TEXT("CLI");
	}
}

// ══════════════════════════════════════════════════════════════════════════
// ACatPowerCable
// ══════════════════════════════════════════════════════════════════════════

ACatPowerCable::ACatPowerCable()
{
	PrimaryActorTick.bCanEverTick = true;
	// After physics: the plug's root pose is read fresh, so the cord end doesn't trail it a frame.
	PrimaryActorTick.TickGroup = TG_PostPhysics;

	// Replicated: the prop sync only tracks replicated actors (it addresses props by actor), and
	// SeatedSocket rides this channel. Always relevant — a prototype room, and a plug that stops
	// being relevant would stop being a follower.
	bReplicates     = true;
	bAlwaysRelevant = true;

	// The charge-smash honours this tag on every machine (ACatBase::Multicast_BumperHitGC): a
	// sprinting cat must not shatter the plug.
	Tags.Add(TEXT("HeavyProp"));

	static ConstructorHelpers::FObjectFinder<UStaticMesh>         Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh>         Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface>  Basic(TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	static ConstructorHelpers::FObjectFinder<UGeometryCollection> PlugAsset(TEXT("/Game/Blueprints/GC_Cylinder.GC_Cylinder"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface>  PlugMaterial(TEXT("/Game/Materials/M_PowerPlug.M_PowerPlug"));

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	WallBox = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("WallBox"));
	WallBox->SetupAttachment(Root);
	WallBox->SetStaticMesh(Cube.Object);
	WallBox->SetMaterial(0, Basic.Object);
	WallBox->SetRelativeLocation(FVector(20.0f, 0.0f, 35.0f));
	WallBox->SetRelativeScale3D(FVector(0.4f, 0.6f, 0.7f));
	WallBox->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);

	// The plug mirrors BP_Destructible_Base's Geometry Collection (read live from TestMap_02,
	// 2026-12-12): object type Destructible, blocks every channel, simulating, collision damage
	// OFF. Scale 0.5 = the S prop band (Docs/world-metrics.md §5), whose carry and bump feel are
	// already known. bUpdateComponentTransformToRootBone stays at its default (off), like every
	// prop — so only the physics moves, and anything positional must read the ROOT.
	Plug = CreateDefaultSubobject<UGeometryCollectionComponent>(TEXT("Plug"));
	Plug->SetupAttachment(Root);
	Plug->SetRelativeLocation(FVector(150.0f, 0.0f, 26.0f));
	Plug->SetRelativeScale3D(FVector(0.5f));
	Plug->RestCollection = PlugAsset.Object.Get();
	if (PlugMaterial.Object)
	{
		Plug->SetMaterial(0, PlugMaterial.Object);
	}
	Plug->bEnableDamageFromCollision = false;
	Plug->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Plug->SetCollisionResponseToAllChannels(ECR_Block);
	Plug->SetCanEverAffectNavigation(false);

	SeatedPlugMesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("SeatedPlugMesh"));
	SeatedPlugMesh->SetupAttachment(Root);
	SeatedPlugMesh->SetStaticMesh(Cylinder.Object);
	SeatedPlugMesh->SetMaterial(0, PlugMaterial.Object ? PlugMaterial.Object.Get() : Basic.Object.Get());
	SeatedPlugMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SeatedPlugMesh->SetUsingAbsoluteLocation(true);
	SeatedPlugMesh->SetUsingAbsoluteRotation(true);
	SeatedPlugMesh->SetUsingAbsoluteScale(true);
	SeatedPlugMesh->SetVisibility(false);

	PlugFollow = CreateDefaultSubobject<USceneComponent>(TEXT("PlugFollow"));
	PlugFollow->SetupAttachment(Root);
	PlugFollow->SetUsingAbsoluteLocation(true);
	PlugFollow->SetUsingAbsoluteRotation(true);
	PlugFollow->SetUsingAbsoluteScale(true);

	Rope = CreateDefaultSubobject<UCableComponent>(TEXT("Rope"));
	Rope->SetupAttachment(Root);
	Rope->SetMaterial(0, Basic.Object);
	Rope->bAttachStart     = true;
	Rope->bAttachEnd       = true;
	Rope->NumSegments      = 28;
	Rope->NumSides         = 8;
	Rope->SolverIterations = 4;
	// The cord's collision is its own particle sweeps on its object-type channel (PhysicsBody by
	// default). World geometry only: colliding with cats or with its own plug makes it twitch.
	Rope->SetCollisionResponseToAllChannels(ECR_Ignore);
	Rope->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
}

void ACatPowerCable::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(ACatPowerCable, SeatedSocket);
}

void ACatPowerCable::ApplyCordSettings()
{
	Rope->SetRelativeLocation(AnchorOffset);
	Rope->CableLength      = CordLength;
	Rope->CableWidth       = CordWidth;
	Rope->bEnableCollision = bCordCollision;
	// By property name, so the link survives a save (SetAttachEndToComponent's is transient).
	Rope->SetAttachEndTo(this, GET_MEMBER_NAME_CHECKED(ACatPowerCable, PlugFollow));
	// The cord leaves the plug's back end (-Z); seated, +Z points into the socket.
	Rope->EndLocation = FVector(0.0f, 0.0f, -GetPlugHalfLength());

	SeatedPlugMesh->SetWorldScale3D(Plug->GetComponentScale());
}

void ACatPowerCable::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	ApplyCordSettings();
	// Editor preview: the plug hasn't moved, so its component IS where it is.
	PlugFollow->SetWorldLocationAndRotation(Plug->GetComponentLocation(), Plug->GetComponentQuat());
}

void ACatPowerCable::BeginPlay()
{
	Super::BeginPlay();
	ApplyCordSettings();
	PlugFollow->SetWorldLocationAndRotation(Plug->GetComponentLocation(), Plug->GetComponentQuat());

	Tint(WallBox, FLinearColor(0.12f, 0.12f, 0.14f));
	if (UMaterialInstanceDynamic* RopeMID = Rope->CreateDynamicMaterialInstance(0))
	{
		RopeMID->SetVectorParameterValue(TEXT("Color"), FLinearColor(0.03f, 0.03f, 0.03f));
	}

	if (!Plug->GetRestCollection())
	{
		UE_LOG(LogCatVentures, Warning, TEXT("[Cord] %s '%s' has no plug asset — /Game/Blueprints/GC_Cylinder failed to load"),
			RoleTag(this), *GetName());
	}
	UE_LOG(LogCatVentures, Log, TEXT("[Cord] %s '%s' ready — cord %.0f cm, plug %.0f cm from its box"),
		RoleTag(this), *GetName(), CordLength, FVector::Dist(GetAnchorLocation(), GetPlugLocation()));

	// A cable that replicated in already seated (not reachable today — PreLogin refuses late
	// joiners — but the state is replicated, so honour it).
	if (SeatedSocket)
	{
		ApplySeated();
	}
}

FVector ACatPowerCable::GetPlugLocation() const
{
	return ACatBase::GetPropWorldLocation(Plug);
}

FVector ACatPowerCable::GetAnchorLocation() const
{
	return GetActorTransform().TransformPosition(AnchorOffset);
}

float ACatPowerCable::GetPlugHalfLength() const
{
	return PlugHalfLengthAtUnitScale * Plug->GetRelativeScale3D().Z;
}

ACatBase* ACatPowerCable::FindHolder() const
{
	for (TActorIterator<ACatBase> It(GetWorld()); It; ++It)
	{
		if (It->IsGrabbing() && It->GetGrabbedComponent() == Plug)
		{
			return *It;
		}
	}
	return nullptr;
}

ACatBase* ACatPowerCable::ReleaseHolders()
{
	ACatBase* First = nullptr;
	for (TActorIterator<ACatBase> It(GetWorld()); It; ++It)
	{
		if (It->IsGrabbing() && It->GetGrabbedComponent() == Plug)
		{
			if (!First) First = *It;
			It->ForceReleaseGrab();
		}
	}
	return First;
}

void ACatPowerCable::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	if (HasAuthority() && !IsSeated())
	{
		ServerTick();
	}

	// ── Cosmetics, every machine ──
	if (bSeatApplied)
	{
		if (!bSeatLanded && SeatedSocket)
		{
			SeatElapsed += DeltaTime;
			const float Alpha = FMath::Clamp(SeatElapsed / FMath::Max(SeatTime, 0.01f), 0.0f, 1.0f);
			const float Eased = Alpha * Alpha * Alpha;   // accelerates into a hard stop (the jam's clunk)
			const FTransform To = SeatedSocket->GetSeatTransform(GetPlugHalfLength());
			SeatedPlugMesh->SetWorldLocationAndRotation(
				FMath::Lerp(SeatFrom.GetLocation(), To.GetLocation(), Eased),
				FQuat::Slerp(SeatFrom.GetRotation(), To.GetRotation(), Eased));
			bSeatLanded = Alpha >= 1.0f;
		}
		PlugFollow->SetWorldLocationAndRotation(SeatedPlugMesh->GetComponentLocation(), SeatedPlugMesh->GetComponentQuat());
	}
	else
	{
		const FTransform Pose = Plug->GetRootCurrentTransform();
		PlugFollow->SetWorldLocationAndRotation(Pose.GetLocation(), Pose.GetRotation());
	}
}

void ACatPowerCable::ServerTick()
{
	const FVector PlugLoc = GetPlugLocation();

	// ── Seat: any free socket the plug has come within reach of ──
	for (TActorIterator<ACatPowerSocket> It(GetWorld()); It; ++It)
	{
		if (It->CanSeat() && FVector::Dist(PlugLoc, It->GetMouthLocation()) <= It->SnapRadius)
		{
			ServerSeat(*It);
			return;
		}
	}

	// ── Leash: a CARRIED plug can't go past the cord's length. A plug that is already further out
	// (knocked there by a swat or a bump) may be carried back in, but not further out: the limit
	// follows the closest it has been to the box during this carry.
	ACatBase* Holder = FindHolder();
	if (!Holder)
	{
		bWasHeld = false;
		return;
	}

	const FVector Anchor = GetAnchorLocation();
	const float Dist = FVector::Dist(Anchor, PlugLoc);
	HeldMinDist = bWasHeld ? FMath::Min(HeldMinDist, Dist) : Dist;
	bWasHeld = true;

	const float Limit = FMath::Max(CordLength, HeldMinDist) + LeashSlack;
	if (Dist <= Limit) return;

	ReleaseHolders();
	bWasHeld = false;

	if (LeashKickSpeed > 0.0f)
	{
		// GetMass() on a Geometry Collection is the ASSET's unscaled mass at every scale
		// (CLAUDE.md gotcha) — the real mass is that x scale^3.
		const FVector Scale = Plug->GetComponentScale();
		const float Mass = FMath::Max(Plug->GetMass() * Scale.X * Scale.Y * Scale.Z, 1.0f);
		FVector Back = Anchor - PlugLoc;
		Back.Z = 0.0f;
		Plug->AddImpulseAtLocation(Back.GetSafeNormal() * Mass * LeashKickSpeed, PlugLoc);
	}

	UE_LOG(LogCatVentures, Log, TEXT("[Cord] SRV '%s' LEASH — plug %.0f cm from its box on a %.0f cm cord; '%s' dropped it"),
		*GetName(), Dist, CordLength, *GetNameSafe(Holder));
}

void ACatPowerCable::ServerSeat(ACatPowerSocket* Socket)
{
	const float FromMouth = FVector::Dist(GetPlugLocation(), Socket->GetMouthLocation());

	// Whoever carries it lets go first (the server's own constraint is gone before the freeze).
	const ACatBase* Holder = ReleaseHolders();
	bWasHeld = false;

	// Freeze the real plug where it is. The same dynamic-state field the prop sync uses — a GC
	// ignores SetSimulatePhysics(false). The server's copy stops, the sync sends its last pose,
	// and every client's follower comes to rest on it; ApplySeated then hides it on each machine.
	UCatPropSyncComponent::SetDynamicState(Plug, /*bKinematic=*/true);

	SeatedSocket = Socket;
	Socket->ServerSetSeatedCable(this);
	ForceNetUpdate();

	UE_LOG(LogCatVentures, Log, TEXT("[Cord] SRV '%s' plug SEATED in '%s' — %.0f cm from the mouth, %s"),
		*GetName(), *Socket->GetName(), FromMouth,
		Holder ? *FString::Printf(TEXT("carried by '%s'"), *Holder->GetName()) : TEXT("nobody carrying it"));

	ApplySeated();   // the server's own view (a listen host); clients get it from the RepNotify
}

void ACatPowerCable::OnRep_SeatedSocket()
{
	if (SeatedSocket)
	{
		ApplySeated();
	}
}

void ACatPowerCable::ApplySeated()
{
	if (bSeatApplied) return;
	bSeatApplied = true;
	bSeatLanded  = false;
	SeatElapsed  = 0.0f;

	// The stand-in starts where THIS machine's copy of the plug is, so nothing pops.
	SeatFrom = Plug->GetRootCurrentTransform();
	SeatedPlugMesh->SetWorldLocationAndRotation(SeatFrom.GetLocation(), SeatFrom.GetRotation());
	SeatedPlugMesh->SetWorldScale3D(Plug->GetComponentScale());
	SeatedPlugMesh->SetVisibility(true);

	// The real plug is frozen (server) or a kinematic follower (clients) from here on. Hide it and
	// take it off every channel so nothing bumps into an invisible body. Object-type queries still
	// find it — ACatBase::Server_Grab refuses a seated plug by asking IsSeated().
	Plug->SetVisibility(false, true);
	Plug->SetCollisionResponseToAllChannels(ECR_Ignore);

	UE_LOG(LogCatVentures, Log, TEXT("[Cord] %s '%s' driving home into '%s'"),
		RoleTag(this), *GetName(), *GetNameSafe(SeatedSocket));
}

// ══════════════════════════════════════════════════════════════════════════
// ACatPowerSocket
// ══════════════════════════════════════════════════════════════════════════

ACatPowerSocket::ACatPowerSocket()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates     = true;
	bAlwaysRelevant = true;

	static ConstructorHelpers::FObjectFinder<UStaticMesh>        Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh>        Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> Basic(TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	Housing = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Housing"));
	Housing->SetupAttachment(Root);
	Housing->SetStaticMesh(Cube.Object);
	Housing->SetMaterial(0, Basic.Object);
	Housing->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);

	Lamp = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Lamp"));
	Lamp->SetupAttachment(Root);
	Lamp->SetStaticMesh(Sphere.Object);
	Lamp->SetMaterial(0, Basic.Object);
	Lamp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Lamp->SetRelativeScale3D(FVector(0.22f));

	StatusLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("StatusLight"));
	StatusLight->SetupAttachment(Root);
	StatusLight->IntensityUnits    = ELightUnits::Candelas;
	StatusLight->Intensity         = 6.0f;
	StatusLight->AttenuationRadius = 400.0f;
	StatusLight->CastShadows       = false;
	StatusLight->LightColor        = WaitingColor.ToFColor(true);

	ApplyLayout();
}

void ACatPowerSocket::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(ACatPowerSocket, SeatedCable);
}

void ACatPowerSocket::ApplyLayout()
{
	// The face (the mouth) is the actor origin; the housing goes back from it along -X.
	Housing->SetRelativeLocation(FVector(-HousingSize.X * 0.5f, 0.0f, 0.0f));
	Housing->SetRelativeScale3D(HousingSize / 100.0f);
	Lamp->SetRelativeLocation(FVector(-HousingSize.X * 0.5f, 0.0f, HousingSize.Z * 0.5f + 8.0f));
	StatusLight->SetRelativeLocation(FVector(20.0f, 0.0f, HousingSize.Z * 0.5f + 20.0f));
}

void ACatPowerSocket::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	ApplyLayout();
}

void ACatPowerSocket::BeginPlay()
{
	Super::BeginPlay();
	ApplyLayout();
	Tint(Housing, FLinearColor(0.12f, 0.12f, 0.14f));
	LampMID = Tint(Lamp, WaitingColor);
	RefreshColor();
}

FVector ACatPowerSocket::GetMouthLocation() const
{
	return GetActorLocation();
}

FTransform ACatPowerSocket::GetSeatTransform(float PlugHalfLength) const
{
	const FVector Out = GetActorForwardVector();
	const FVector Tip = GetActorLocation() - Out * SeatDepth;
	const FQuat Rot = FRotationMatrix::MakeFromZX(-Out, GetActorUpVector()).ToQuat();
	return FTransform(Rot, Tip + Out * PlugHalfLength);
}

void ACatPowerSocket::ServerSetSeatedCable(ACatPowerCable* Cable)
{
	if (!HasAuthority()) return;
	SeatedCable = Cable;
	ForceNetUpdate();
	RefreshColor();
}

void ACatPowerSocket::OnRep_SeatedCable()
{
	RefreshColor();
}

void ACatPowerSocket::RefreshColor()
{
	const FLinearColor& Color = IsPowered() ? PoweredColor : WaitingColor;
	if (LampMID)
	{
		LampMID->SetVectorParameterValue(TEXT("Color"), Color);
	}
	StatusLight->SetLightColor(Color);
}

void ACatPowerSocket::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	// The light swells while a loose plug is close — "this is where it goes". Cosmetic, per machine.
	float Target = 6.0f;
	if (IsPowered())
	{
		Target = 60.0f;
	}
	else
	{
		const FVector Mouth = GetMouthLocation();
		for (TActorIterator<ACatPowerCable> It(GetWorld()); It; ++It)
		{
			if (!It->IsSeated() && FVector::Dist(It->GetPlugLocation(), Mouth) <= SnapRadius * 3.0f)
			{
				Target = 30.0f;
				break;
			}
		}
	}
	StatusLight->SetIntensity(FMath::FInterpTo(StatusLight->Intensity, Target, DeltaTime, 10.0f));
}

// ══════════════════════════════════════════════════════════════════════════
// ACatPowerGate
// ══════════════════════════════════════════════════════════════════════════

ACatPowerGate::ACatPowerGate()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates     = true;
	bAlwaysRelevant = true;

	static ConstructorHelpers::FObjectFinder<UStaticMesh>        Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> Basic(TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	Door = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Door"));
	Door->SetupAttachment(Root);
	Door->SetStaticMesh(Cube.Object);
	Door->SetMaterial(0, Basic.Object);
	Door->SetMobility(EComponentMobility::Movable);
	Door->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);

	ApplyLayout();
}

void ACatPowerGate::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(ACatPowerGate, bOpen);
}

void ACatPowerGate::ApplyLayout()
{
	const float Eased = FMath::SmoothStep(0.0f, 1.0f, OpenAlpha);
	Door->SetRelativeScale3D(DoorSize / 100.0f);
	Door->SetRelativeLocation(FVector(0.0f, 0.0f, DoorSize.Z * 0.5f) + OpenOffset * Eased);
}

void ACatPowerGate::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	ApplyLayout();
}

void ACatPowerGate::BeginPlay()
{
	Super::BeginPlay();
	OpenAlpha = bOpen ? 1.0f : 0.0f;
	ApplyLayout();
	Tint(Door, FLinearColor(0.55f, 0.08f, 0.06f));

	if (HasAuthority())
	{
		int32 Valid = 0;
		for (const ACatPowerSocket* Socket : RequiredSockets)
		{
			if (Socket) ++Valid;
		}
		if (Valid == 0)
		{
			UE_LOG(LogCatVentures, Warning, TEXT("[Cord] SRV gate '%s' has no RequiredSockets — it will never open"), *GetName());
		}
		else
		{
			UE_LOG(LogCatVentures, Log, TEXT("[Cord] SRV gate '%s' needs %d socket(s) powered"), *GetName(), Valid);
		}
	}
}

void ACatPowerGate::OnRep_bOpen()
{
	UE_LOG(LogCatVentures, Log, TEXT("[Cord] CLI gate '%s' %s"), *GetName(), bOpen ? TEXT("OPEN") : TEXT("closed"));
}

void ACatPowerGate::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	if (HasAuthority() && !bOpen)
	{
		int32 Needed = 0;
		int32 Powered = 0;
		for (const ACatPowerSocket* Socket : RequiredSockets)
		{
			if (!Socket) continue;
			++Needed;
			if (Socket->IsPowered()) ++Powered;
		}
		if (Powered != LastPowered)
		{
			LastPowered = Powered;
			if (Powered > 0)
			{
				UE_LOG(LogCatVentures, Log, TEXT("[Cord] SRV gate '%s' — %d of %d socket(s) powered"), *GetName(), Powered, Needed);
			}
		}
		if (Needed > 0 && Powered == Needed)
		{
			bOpen = true;
			ForceNetUpdate();
			UE_LOG(LogCatVentures, Log, TEXT("[Cord] SRV gate '%s' OPEN"), *GetName());
		}
	}

	// The slab moves on every machine from the replicated flag.
	const float Target = bOpen ? 1.0f : 0.0f;
	if (!FMath::IsNearlyEqual(OpenAlpha, Target))
	{
		OpenAlpha = FMath::FInterpConstantTo(OpenAlpha, Target, DeltaTime, 1.0f / FMath::Max(OpenTime, 0.05f));
		ApplyLayout();
	}
}
