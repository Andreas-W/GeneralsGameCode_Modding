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
// FILE: RepairBuildingCrateCollide.h
// Desc:   A unit (a mobile crate, like the saboteur) that repairs the friendly or neutral structure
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
class RepairBuildingCrateCollideModuleData : public CrateCollideModuleData
{
public:
	Bool m_repairAllies;			///< can repair our own and allied structures
	Bool m_repairNeutral;			///< can repair structures we are neutral to (civilians, the neutral player)
	Real m_repairAmount;			///< health restored
	Real m_repairPercent;			///< share of the maximum health restored, on top of m_repairAmount

	RepairBuildingCrateCollideModuleData()
	{
		m_repairAllies = TRUE;
		m_repairNeutral = TRUE;
		m_repairAmount = 0.0f;
		m_repairPercent = 0.0f;

		// The targets are structures, often owned by the neutral player.
		m_isBuildingPickup = TRUE;
		m_isAllowNeutralPlayer = TRUE;
	}

	static void buildFieldParse(MultiIniFieldParse& p)
	{
		CrateCollideModuleData::buildFieldParse(p);

		static const FieldParse dataFieldParse[] =
		{
			{ "RepairAllies", INI::parseBool, nullptr, offsetof( RepairBuildingCrateCollideModuleData, m_repairAllies ) },
			{ "RepairNeutral", INI::parseBool, nullptr, offsetof( RepairBuildingCrateCollideModuleData, m_repairNeutral ) },
			{ "RepairAmount", INI::parseReal, nullptr, offsetof( RepairBuildingCrateCollideModuleData, m_repairAmount ) },
			{ "RepairPercent", INI::parsePercentToReal, nullptr, offsetof( RepairBuildingCrateCollideModuleData, m_repairPercent ) },
			{ 0, 0, 0, 0 }
		};
		p.add( dataFieldParse );
	}

};

//-------------------------------------------------------------------------------------------------
class RepairBuildingCrateCollide : public CrateCollide
{

	MEMORY_POOL_GLUE_WITH_USERLOOKUP_CREATE( RepairBuildingCrateCollide, "RepairBuildingCrateCollide" )
	MAKE_STANDARD_MODULE_MACRO_WITH_MODULE_DATA( RepairBuildingCrateCollide, RepairBuildingCrateCollideModuleData );

public:

	RepairBuildingCrateCollide( Thing *thing, const ModuleData* moduleData );
	// virtual destructor prototype provided by memory pool declaration

	/// Whether 'obj' has a module of this kind that would repair 'target' by entering it.
	static Bool canRepairByEntering( const Object *obj, const Object *target );

protected:

	/// This allows specific vetoes to certain types of crates and their data
	virtual Bool isValidToExecute( const Object *other ) const override;

	/// This is the game logic execution function that all real CrateCollides will implement
	virtual Bool executeCrateBehavior( Object *other ) override;

};
