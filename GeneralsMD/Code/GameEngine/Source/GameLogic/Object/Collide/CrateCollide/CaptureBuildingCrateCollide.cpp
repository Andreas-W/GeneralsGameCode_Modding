/*
**	Command & Conquer Generals Zero Hour(tm)
**	Copyright 2025 Electronic Arts Inc.
**
**	This program is free software: you can redistribute it and/or modify
**	it under the terms of the GNU General Public License as published by
**	the Free Software Foundation, either version 3 of the License, or
**	(at your option) any later version.
**
**	This program is distributed in the hope that it will be useful,
**	but WITHOUT ANY WARRANTY; without even the implied warranty of
**	MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
**	GNU General Public License for more details.
**
**	You should have received a copy of the GNU General Public License
**	along with this program.  If not, see <http://www.gnu.org/licenses/>.
*/

///////////////////////////////////////////////////////////////////////////////////////////////////
//
// FILE: CaptureBuildingCrateCollide.cpp
// Desc:   A unit (a mobile crate, like the saboteur) that captures the neutral or enemy structure
//         it enters. The unit is used up.
//
///////////////////////////////////////////////////////////////////////////////////////////////////

// INCLUDES ///////////////////////////////////////////////////////////////////////////////////////
#include "PreRTS.h"	// This must go first in EVERY cpp file in the GameEngine

#include "Common/Player.h"
#include "Common/Radar.h"
#include "Common/Xfer.h"

#include "GameClient/Eva.h"

#include "GameLogic/Module/AIUpdate.h"
#include "GameLogic/Module/CaptureBuildingCrateCollide.h"
#include "GameLogic/Module/ContainModule.h"
#include "GameLogic/Object.h"


//-------------------------------------------------------------------------------------------------
//-------------------------------------------------------------------------------------------------
CaptureBuildingCrateCollide::CaptureBuildingCrateCollide( Thing *thing, const ModuleData* moduleData ) : CrateCollide( thing, moduleData )
{
}

//-------------------------------------------------------------------------------------------------
//-------------------------------------------------------------------------------------------------
CaptureBuildingCrateCollide::~CaptureBuildingCrateCollide()
{
}

//-------------------------------------------------------------------------------------------------
//-------------------------------------------------------------------------------------------------
Bool CaptureBuildingCrateCollide::isValidToExecute( const Object *other ) const
{
	if( !CrateCollide::isValidToExecute(other) )
		return FALSE;

	if( other->isEffectivelyDead() )
		return FALSE;

	if( !other->isKindOf( KINDOF_STRUCTURE ) || other->isKindOf( KINDOF_IMMUNE_TO_CAPTURE ) )
		return FALSE;

	if( other->getStatusBits().testForAny( MAKE_OBJECT_STATUS_MASK2( OBJECT_STATUS_UNDER_CONSTRUCTION, OBJECT_STATUS_SOLD ) ) )
		return FALSE;

	// An undetected stealthed structure cannot be captured.
	if( other->testStatus( OBJECT_STATUS_STEALTHED ) &&
			!other->testStatus( OBJECT_STATUS_DETECTED ) &&
			!other->testStatus( OBJECT_STATUS_DISGUISED ) )
	{
		return FALSE;
	}

	const CaptureBuildingCrateCollideModuleData *data = getCaptureBuildingCrateCollideModuleData();
	Relationship r = getObject()->getRelationship( other );
	if( r == ENEMIES )
	{
		if( !data->m_captureEnemy )
			return FALSE;
	}
	else if( r == NEUTRAL )
	{
		if( !data->m_captureNeutral )
			return FALSE;
		if( data->m_neutralRequiresCapturable && !other->isKindOf( KINDOF_CAPTURABLE ) )
			return FALSE;
	}
	else
	{
		return FALSE;
	}

	// An occupied garrison gives itself back to its original owner when the occupants leave,
	// which would undo the capture.
	const ContainModuleInterface *contain = other->getContain();
	if( contain && contain->isGarrisonable() && contain->getContainCount() > 0 )
		return FALSE;

	return TRUE;
}

//-------------------------------------------------------------------------------------------------
//-------------------------------------------------------------------------------------------------
Bool CaptureBuildingCrateCollide::executeCrateBehavior( Object *other )
{
	// Only capture the structure we were ordered into, not one we brush past on the way.
	Object *obj = getObject();
	AIUpdateInterface* ai = obj->getAIUpdateInterface();
	if( ai && ai->getGoalObject() != other )
		return FALSE;

	Player *newOwner = obj->getControllingPlayer();
	if( !newOwner )
		return FALSE;

	if( other->checkAndDetonateBoobyTrap( obj ) )
	{
		if( other->isEffectivelyDead() || obj->isEffectivelyDead() )
			return FALSE;
	}

	// Asked before the owner changes.
	Bool victimIsLocal = other->isLocallyViewed();

	// Cancels production, kicks out contents that are kicked out on capture,
	// and pings the victim's radar.
	other->defect( newOwner->getDefaultTeam(), 1 ); // one frame of flash!

	if( other->getControllingPlayer() != newOwner )
		return FALSE; // defect refused; keep the unit

	if( victimIsLocal )
		TheEva->setShouldPlay( EVA_BuildingStolen );

	if( obj->isLocallyViewed() )
	{
		TheEva->setShouldPlay( EVA_BuildingCaptured );
		TheRadar->tryEvent( RADAR_EVENT_INFORMATION, other->getPosition() );
	}

	newOwner->getAcademyStats()->recordBuildingCapture();

	return TRUE;
}

// ------------------------------------------------------------------------------------------------
/** CRC */
// ------------------------------------------------------------------------------------------------
void CaptureBuildingCrateCollide::crc( Xfer *xfer )
{

	// extend base class
	CrateCollide::crc( xfer );

}

// ------------------------------------------------------------------------------------------------
/** Xfer method
	* Version Info:
	* 1: Initial version */
// ------------------------------------------------------------------------------------------------
void CaptureBuildingCrateCollide::xfer( Xfer *xfer )
{

	// version
	XferVersion currentVersion = 1;
	XferVersion version = currentVersion;
	xfer->xferVersion( &version, currentVersion );

	// extend base class
	CrateCollide::xfer( xfer );

}

// ------------------------------------------------------------------------------------------------
/** Load post process */
// ------------------------------------------------------------------------------------------------
void CaptureBuildingCrateCollide::loadPostProcess()
{

	// extend base class
	CrateCollide::loadPostProcess();

}
