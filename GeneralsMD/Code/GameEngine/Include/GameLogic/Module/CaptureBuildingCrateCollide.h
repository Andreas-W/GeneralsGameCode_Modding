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
// FILE: CaptureBuildingCrateCollide.h
// Desc:   A unit (a mobile crate, like the saboteur) that captures the neutral or enemy structure
//         it enters. The unit is used up.
//
///////////////////////////////////////////////////////////////////////////////////////////////////

#pragma once

// INCLUDES ///////////////////////////////////////////////////////////////////////////////////////
#include "Common/Module.h"
#include "GameLogic/Module/CrateCollide.h"

// FORWARD REFERENCES /////////////////////////////////////////////////////////////////////////////
class Thing;

//-------------------------------------------------------------------------------------------------
class CaptureBuildingCrateCollideModuleData : public CrateCollideModuleData
{
public:
	Bool m_captureEnemy;								///< can capture structures of enemies
	Bool m_captureNeutral;							///< can capture structures we are neutral to (civilians, the neutral player)
	Bool m_neutralRequiresCapturable;		///< non-enemy structures must be KindOf CAPTURABLE

	CaptureBuildingCrateCollideModuleData()
	{
		m_captureEnemy = TRUE;
		m_captureNeutral = TRUE;
		m_neutralRequiresCapturable = TRUE;

		// The targets are structures, often owned by the neutral player.
		m_isBuildingPickup = TRUE;
		m_isAllowNeutralPlayer = TRUE;
	}

	static void buildFieldParse(MultiIniFieldParse& p)
	{
		CrateCollideModuleData::buildFieldParse(p);

		static const FieldParse dataFieldParse[] =
		{
			{ "CaptureEnemy", INI::parseBool, nullptr, offsetof( CaptureBuildingCrateCollideModuleData, m_captureEnemy ) },
			{ "CaptureNeutral", INI::parseBool, nullptr, offsetof( CaptureBuildingCrateCollideModuleData, m_captureNeutral ) },
			{ "NeutralRequiresCapturable", INI::parseBool, nullptr, offsetof( CaptureBuildingCrateCollideModuleData, m_neutralRequiresCapturable ) },
			{ 0, 0, 0, 0 }
		};
		p.add( dataFieldParse );
	}

};

//-------------------------------------------------------------------------------------------------
class CaptureBuildingCrateCollide : public CrateCollide
{

	MEMORY_POOL_GLUE_WITH_USERLOOKUP_CREATE( CaptureBuildingCrateCollide, "CaptureBuildingCrateCollide" )
	MAKE_STANDARD_MODULE_MACRO_WITH_MODULE_DATA( CaptureBuildingCrateCollide, CaptureBuildingCrateCollideModuleData );

public:

	CaptureBuildingCrateCollide( Thing *thing, const ModuleData* moduleData );
	// virtual destructor prototype provided by memory pool declaration

protected:

	/// This allows specific vetoes to certain types of crates and their data
	virtual Bool isValidToExecute( const Object *other ) const override;

	/// This is the game logic execution function that all real CrateCollides will implement
	virtual Bool executeCrateBehavior( Object *other ) override;

	// Uses the saboteur's command path: its cursor, the enter order and command button hunting.
	virtual Bool isSabotageBuildingCrateCollide() const override { return TRUE; }

};
