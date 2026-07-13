# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

"""Test system explorer units settings."""

import pytest

import ansys.zemax.opticstudio as zmx
from ansys.zemax.opticstudio.sysdata.units import SystemUnits


@pytest.fixture(scope="module")
def default_seq_sys(zos_conn):
    yield zos_conn.reset_system(mode="seq")


@pytest.fixture()
def units(default_seq_sys):
    """Get the SystemUnits object and restore all units after the module finishes."""
    su = default_seq_sys.system_data.units
    # Save original values
    original_lens = su.lens_units
    original_cad = su.cad_units
    original_cad_use_lens = su.use_lens_units_for_cad
    original_source = su.source_units
    original_analysis = su.analysis_units
    original_afocal = su.afocal_units
    original_mtf = su.mtf_units

    yield su

    # Restore original values
    su.lens_units = original_lens
    su.cad_units = original_cad
    su.use_lens_units_for_cad = original_cad_use_lens
    su.source_units = original_source
    su.analysis_units = original_analysis
    su.afocal_units = original_afocal
    su.mtf_units = original_mtf


class TestSystemUnitsInstance:
    """Test that units object is the correct type."""

    def test_units_is_system_units(self, units):
        assert isinstance(units, SystemUnits)

    def test_str_representation(self, units):
        result = str(units)
        assert "Units data" in result
        assert "Lens Units" in result
        assert "Source Units" in result
        assert "Analysis Units" in result
        assert "Afocal Units" in result
        assert "MTF Units" in result
        assert "CAD Units" in result


class TestLensUnitsDefaults:
    """Test default lens units."""

    def test_default_lens_units(self, units):
        assert units.lens_units == zmx.Unit("mm")


class TestLensUnitsSetGet:
    """Test setting and getting lens units."""

    @pytest.mark.parametrize(
        "value, expected",
        [
            ("mm", zmx.Unit("mm")),
            ("cm", zmx.Unit("cm")),
            ("in", zmx.Unit("in")),
            ("m", zmx.Unit("m")),
        ],
    )
    def test_set_lens_units_string(self, units, value, expected):
        units.lens_units = value
        assert units.lens_units == expected

    @pytest.mark.parametrize(
        "value",
        [
            zmx.Unit("mm"),
            zmx.Unit("cm"),
            zmx.Unit("in"),
            zmx.Unit("m"),
        ],
    )
    def test_set_lens_units_unit(self, units, value):
        units.lens_units = value
        assert units.lens_units == value

    def test_set_lens_units_invalid(self, units):
        with pytest.raises(ValueError, match="Invalid value"):
            units.lens_units = zmx.Unit("km")


class TestCADUnitsDefaults:
    """Test default CAD units."""

    def test_default_cad_units(self, units):
        assert units.lens_units == zmx.Unit("mm")
        assert units.use_lens_units_for_cad is True
        assert units.cad_units == units.lens_units


class TestCADUnitsSetGet:
    """Test setting and getting CAD units."""

    @pytest.mark.parametrize(
        "value, expected",
        [
            ("mm", zmx.Unit("mm")),
            ("cm", zmx.Unit("cm")),
            ("in", zmx.Unit("in")),
            ("m", zmx.Unit("m")),
        ],
    )
    def test_set_cad_units_string(self, units, value, expected):
        units.cad_units = value
        assert units.cad_units == expected

    @pytest.mark.parametrize(
        "value",
        [
            zmx.Unit("mm"),
            zmx.Unit("cm"),
            zmx.Unit("in"),
            zmx.Unit("m"),
        ],
    )
    def test_set_cad_units_unit(self, units, value):
        units.cad_units = value
        assert units.cad_units == value

    def test_set_cad_units_invalid(self, units):
        with pytest.raises(ValueError, match="Invalid value"):
            units.cad_units = zmx.Unit("km")


class TestSourceUnitsDefaults:
    """Test default source units."""

    def test_default_source_units(self, units):
        assert units.source_units == zmx.Unit("W")


class TestSourceUnitsSetGet:
    """Test setting and getting source units."""

    @pytest.mark.parametrize(
        "value, expected",
        [
            ("W", zmx.Unit("W")),
            ("lumen", zmx.Unit("lumen")),
            ("J", zmx.Unit("J")),
        ],
    )
    def test_set_source_units_string(self, units, value, expected):
        units.source_units = value
        assert units.source_units == expected

    @pytest.mark.parametrize(
        "value",
        [
            zmx.Unit("W"),
            zmx.Unit("lumen"),
            zmx.Unit("J"),
        ],
    )
    def test_set_source_units_unit(self, units, value):
        units.source_units = value
        assert units.source_units == value

    def test_set_source_units_with_prefix(self, units):
        units.source_units = zmx.Unit("mW")
        assert units.source_units == zmx.Unit("mW")

    def test_set_source_units_with_prefix_string(self, units):
        units.source_units = "kW"
        assert units.source_units == zmx.Unit("kW")

    def test_set_source_units_invalid(self, units):
        with pytest.raises(ValueError, match="Invalid value"):
            units.source_units = zmx.Unit("m")


class TestAnalysisUnitsDefaults:
    """Test default analysis units."""

    def test_default_analysis_units(self, units):
        assert units.analysis_units == zmx.Unit("W/cm^2")


class TestAnalysisUnitsSetGet:
    """Test setting and getting analysis units."""

    @pytest.mark.parametrize(
        "value, expected",
        [
            ("W/mm^2", zmx.Unit("W/mm^2")),
            ("W/cm^2", zmx.Unit("W/cm^2")),
            ("W/in^2", zmx.Unit("W/in^2")),
            ("W/m^2", zmx.Unit("W/m^2")),
            ("W/ft^2", zmx.Unit("W/ft^2")),
        ],
    )
    def test_set_analysis_units_string(self, units, value, expected):
        units.analysis_units = value
        assert units.analysis_units == expected

    @pytest.mark.parametrize(
        "value",
        [
            zmx.Unit("W/mm^2"),
            zmx.Unit("W/cm^2"),
            zmx.Unit("W/m^2"),
        ],
    )
    def test_set_analysis_units_unit(self, units, value):
        units.analysis_units = value
        assert units.analysis_units == value

    def test_set_analysis_units_invalid(self, units):
        with pytest.raises(ValueError, match="Invalid value"):
            units.analysis_units = zmx.Unit("kg")


class TestAfocalUnitsSetGet:
    """Test setting and getting afocal units."""

    @pytest.mark.parametrize(
        "value, expected",
        [
            ("urad", zmx.Unit("urad")),
            ("mrad", zmx.Unit("mrad")),
            ("rad", zmx.Unit("rad")),
            ("arcsec", zmx.Unit("arcsec")),
            ("arcmin", zmx.Unit("arcmin")),
            ("deg", zmx.Unit("deg")),
        ],
    )
    def test_set_afocal_units_string(self, units, value, expected):
        units.afocal_units = value
        assert units.afocal_units == expected

    @pytest.mark.parametrize(
        "value",
        [
            zmx.Unit("urad"),
            zmx.Unit("mrad"),
            zmx.Unit("rad"),
            zmx.Unit("arcsec"),
            zmx.Unit("arcmin"),
            zmx.Unit("deg"),
        ],
    )
    def test_set_afocal_units_unit(self, units, value):
        units.afocal_units = value
        assert units.afocal_units == value

    def test_set_afocal_units_invalid(self, units):
        with pytest.raises(ValueError, match="Invalid value"):
            units.afocal_units = zmx.Unit("mm")


class TestMTFUnitsSetGet:
    """Test setting and getting MTF units."""

    @pytest.mark.parametrize(
        "value, expected",
        [
            ("1/mm", zmx.Unit("1/mm")),
            ("1/mrad", zmx.Unit("1/mrad")),
        ],
    )
    def test_set_mtf_units_string(self, units, value, expected):
        units.mtf_units = value
        assert units.mtf_units == expected

    @pytest.mark.parametrize(
        "value",
        [
            zmx.Unit("1/mm"),
            zmx.Unit("1/mrad"),
        ],
    )
    def test_set_mtf_units_unit(self, units, value):
        units.mtf_units = value
        assert units.mtf_units == value

    def test_set_mtf_units_with_cycles_prefix(self, units):
        units.mtf_units = "cycles/mm"
        assert units.mtf_units == zmx.Unit("1/mm")

    def test_set_mtf_units_invalid(self, units):
        with pytest.raises(ValueError, match="Invalid value"):
            units.mtf_units = "1/km"


class TestOwner:
    """Test the owner property."""

    def test_owner_is_system_data(self, default_seq_sys, units):
        assert units.owner is default_seq_sys.system_data
