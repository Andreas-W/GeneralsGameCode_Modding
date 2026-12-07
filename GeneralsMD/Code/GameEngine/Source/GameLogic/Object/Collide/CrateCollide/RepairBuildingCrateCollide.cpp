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
// FILE: RepairBuildingCrateCollide.cpp
// Desc:   A unit (a mobile crate, like the saboteur) that repairs the friendly or neutral structure
//         it enters. The unit is used up.
//
///////////////////////////////////////////////////////////////////////////////////////////////////

// INCLUDES ///////////////////////////////////////////////////////////////////////////////////////
#include "PreRTS.h"	// This must go first in EVERY cpp file in the GameEngine

#include "Common/Xfer.h"

#include "GameLogic/GameLogic.h"
#include "GameLogic/Module/AIUpdate.h"
#include "GameLogic/Module/BodyModule.h"
#include "GameLogic/Module/BridgeTowerBehavior.h"
#include "GameLogic/Module/RepairBuildingCrateCollide.h"
#include "GameLogic/Object.h"


//-------------------------------------------------------------------------------------------------
//-------------------------------------------------------------------------------------------------
RepairBuildingCrateCollide::RepairBuildingCrateCollide( Thing *thing, const ModuleData* moduleData ) : CrateCollide( thing, moduleData )
{
}

//-------------------------------------------------------------------------------------------------
//-------------------------------------------------------------------------------------------------
RepairBuildingCrateCollide::~RepairBuildingCrateCollide()
{
}

//-------------------------------------------------------------------------------------------------
//-------------------------------------------------------------------------------------------------
Bool RepairBuildingCrateCollide::canRepairByEntering( const Object *obj, const Object *target )
{
	if( obj == nullptr || target == nullptr )
		return FALSE;

	for( BehaviorModule** m = obj->getBehaviorModules(); *m; ++m )
	{
		const RepairBuildingCrateCollide *repair = dynamic_cast<const RepairBuildingCrateCollide*>( *m );
		if( repair && repair->isValidToExecute( target ) )
			return TRUE;
	}
	return FALSE;
}

//-------------------------------------------------------------------------------------------------
//-------------------------------------------------------------------------------------------------
Bool RepairBuildingCrateCollide::isValidToExecute( const Object *other ) const
{
	if( !CrateCollide::isValidToExecute(other) )
		return FALSE;

	if( other->isEffectivelyDead() )
		return FALSE;

	if( !other->isKindOf( KINDOF_STRUCTURE ) || other->isKindOf( KINDOF_REBUILD_HOLE ) )
		return FALSE;

	if( other->getStatusBits().testForAny( MAKE_OBJECT_STATUS_MASK2( OBJECT_STATUS_UNDER_CONSTRUCTION, OBJECT_STATUS_SOLD ) ) )
		return FALSE;

	const RepairBuildingCrateCollideModuleData *data = getRepairBuildingCrateCollideModuleData();
	Relationship r = getObject()->getRelationship( other );
	if( r == ALLIES )
	{
		if( !data->m_repairAllies )
			return FALSE;
	}
	else if( r == NEUTRAL )
	{
		if( !data->m_repairNeutral )
			return FALSE;
	}
	else
	{
		return FALSE;
	}

	const BodyModuleInterface *body = other->getBodyModule();
	if( body == nullptr || body->getHealth() >= body->getMaxHealth() )
		return FALSE;

	// When the unit can also capture the structure (CaptureBuildingCrateCollide), capturing wins.
	for( BehaviorModule** m = getObject()->getBehaviorModules(); *m; ++m )
	{
		const CollideModuleInterface *collide = (*m)->getCollide();
		if( collide && collide->isSabotageBuildingCrateCollide() && collide->wouldLikeToCollideWith( other ) )
			return FALSE;
	}

	return TRUE;
}

//-------------------------------------------------------------------------------------------------
//-------------------------------------------------------------------------------------------------
Bool RepairBuildingCrateCollide::executeCrateBehavior( Object *other )
{
	// Only repair the structure we were ordered into, not one we brush past on the way.
	Object *obj = getObject();
	AIUpdateInterface* ai = obj->getAIUpdateInterface();
	if( ai && ai->getGoalObject() != other )
		return FALSE;

	BodyModuleInterface *body = other->getBodyModule();
	if( body == nullptr )
		return FALSE;

	const RepairBuildingCrateCollideModuleData *data = getRepairBuildingCrateCollideModuleData();
	Real amount = data->m_repairAmount + data->m_repairPercent * body->getMaxHealth();
	if( amount <= 0.0f )
		amount = body->getMaxHealth(); // neither amount given: repair fully

	// A destroyed bridge comes back only when a tower is healed to full health
	// (BridgeTowerBehavior::onHealing), so a tower of a destroyed bridge is always repaired fully.
	if( other->isKindOf( KINDOF_BRIDGE_TOWER ) )
	{
		BridgeTowerBehaviorInterface *tower = BridgeTowerBehavior::getBridgeTowerBehaviorInterfaceFromObject( other );
		Object *bridge = tower ? TheGameLogic->findObjectByID( tower->getBridgeID() ) : nullptr;
		const BodyModuleInterface *bridgeBody = bridge ? bridge->getBodyModule() : nullptr;
		if( bridgeBody && bridgeBody->getHealth() <= 0.0f )
			amount = body->getMaxHealth();
	}

	other->attemptHealing( amount, obj );

	return TRUE;
}

// ------------------------------------------------------------------------------------------------
/** CRC */
// ------------------------------------------------------------------------------------------------
void RepairBuildingCrateCollide::crc( Xfer *xfer )
{

	// extend base class
	CrateCollide::crc( xfer );

}

// ------------------------------------------------------------------------------------------------
/** Xfer method
	* Version Info:
	* 1: Initial version */
// ------------------------------------------------------------------------------------------------
void RepairBuildingCrateCollide::xfer( Xfer *xfer )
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
void RepairBuildingCrateCollide::loadPostProcess()
{

	// extend base class
	CrateCollide::loadPostProcess();

}
