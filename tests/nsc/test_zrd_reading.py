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

"""Test NSC Ray Trace generating then reading ZRD file."""

import shutil

from numpy.testing import assert_allclose
import pytest

import ansys.zemax.opticstudio as zmx

from ..utils import assert_count_log_level

_NUM_RAYS_PER_SOURCE = 100


@pytest.fixture(scope="module")
def nsc_data_sys(zos_conn):
    zos_conn.load_sample("Short course/Illumination & Stray Light/Double Gauss for Sun Shield.zmx")
    opsys_: zmx.typing.NscSystem = zos_conn.primary_system

    # Let's tune down the number of rays for testing, to keep things
    # running in reasonable time with not too much memory required
    for source in opsys_.filter_sources():
        source.num_analysis_rays = _NUM_RAYS_PER_SOURCE

    # If a default ZRD file exists already, move it to a back-up file...
    default_zrd_file = opsys_.filepath.with_suffix(".ZRD")
    backup_zrd = default_zrd_file.with_suffix(".ZRD.backup")
    if default_zrd_file.is_file():
        shutil.move(default_zrd_file, backup_zrd)

    yield opsys_

    # ... then restore it once we are done with these tests
    if backup_zrd.is_file():
        shutil.move(backup_zrd, default_zrd_file)


@pytest.fixture(scope="function")
def remove_default_generated_zrd(nsc_data_sys):
    default_zrd_file = nsc_data_sys.filepath.with_suffix(".ZRD")

    yield

    if default_zrd_file.is_file():
        default_zrd_file.unlink()


@pytest.mark.parametrize(
    "zrd_format",
    (
        zmx.ZRDFormatType.CompressedBasicData,
        zmx.ZRDFormatType.CompressedFullData,
        zmx.ZRDFormatType.UncompressedFullData,
    ),
)
def test_run_nsc_trace_generate_default_zrd_read_all(nsc_data_sys, remove_default_generated_zrd, zrd_format):
    opsys = nsc_data_sys

    out = opsys.tools.run_nsc_ray_trace(rayfile=zmx.ZRDFileOption(format_type=zrd_format))

    assert out.metadata.zrd_file.is_file()
    assert out.metadata.zrd_file == opsys.filepath.with_suffix(".ZRD")
    assert out.metadata.zrd_format == zrd_format

    if zmx.get_zos().version.epoch < 2024:
        with pytest.raises(RuntimeError, match="minimum.*version.*24.*required"):
            out.read_all_rays()
    else:
        rays = out.read_all_rays()

        assert rays

        expect_num = sum(source.num_analysis_rays.value for source in opsys.filter_sources())

        assert rays.num_rays == expect_num
        assert rays.wavelengths.size == expect_num
        assert rays.num_segs_per_ray.size == expect_num


@pytest.mark.parametrize(
    "zrd_format",
    (
        zmx.ZRDFormatType.CompressedBasicData,
        zmx.ZRDFormatType.CompressedFullData,
        zmx.ZRDFormatType.UncompressedFullData,
    ),
)
def test_run_nsc_trace_generate_named_zrd_read_all(nsc_data_sys, zrd_format):
    opsys = nsc_data_sys

    name = "pyzos_testing_nscdata"
    out = opsys.tools.run_nsc_ray_trace(rayfile=zmx.ZRDFileOption(name, format_type=zrd_format))

    assert out.metadata.zrd_file.is_file()
    assert out.metadata.zrd_file == opsys.filepath.with_name(name).with_suffix(".ZRD")
    assert out.metadata.zrd_format == zrd_format

    if zmx.get_zos().version.epoch < 2024:
        with pytest.raises(RuntimeError, match="minimum.*version.*24.*required"):
            out.read_all_rays()
    else:
        rays = out.read_all_rays()

        assert rays

        expect_num = sum(source.num_analysis_rays.value for source in opsys.filter_sources())

        assert rays.num_rays == expect_num
        assert rays.wavelengths.size == expect_num
        assert rays.num_segs_per_ray.size == expect_num

    out.metadata.zrd_file.unlink()


@pytest.mark.parametrize(
    "zrd_format",
    (
        zmx.ZRDFormatType.CompressedBasicData,
        zmx.ZRDFormatType.CompressedFullData,
        zmx.ZRDFormatType.UncompressedFullData,
    ),
)
def test_run_nsc_trace_generate_default_zrd_read_in_ray_blocks(nsc_data_sys, remove_default_generated_zrd, zrd_format):
    opsys = nsc_data_sys

    out = opsys.tools.run_nsc_ray_trace(rayfile=zmx.ZRDFileOption(format_type=zrd_format))

    assert out.metadata.zrd_file.is_file()
    assert out.metadata.zrd_file == opsys.filepath.with_suffix(".ZRD")
    assert out.metadata.zrd_format == zrd_format

    expect_num = sum(source.num_analysis_rays.value for source in opsys.filter_sources())

    blocks = 5
    rays_per_block = int(expect_num / blocks)
    if zmx.get_zos().version.epoch < 2024:
        with pytest.raises(RuntimeError, match="minimum.*version.*24.*required"):
            with out.open_zrd() as zrd_handler:
                pass
    else:
        with out.open_zrd() as zrd_handler:
            assert zrd_handler.metadata.zrd_file == out.metadata.zrd_file
            assert zrd_handler.num_rays_read == 0

            count = 0
            while ray_block := zrd_handler.read(rays_per_block):
                assert ray_block.num_rays == rays_per_block
                assert ray_block.wavelengths.size == rays_per_block
                assert ray_block.num_segs_per_ray.size == rays_per_block

                count += 1

            assert count == blocks
            assert zrd_handler.num_rays_read == expect_num


@pytest.mark.parametrize(
    "zrd_format",
    (
        zmx.ZRDFormatType.CompressedBasicData,
        zmx.ZRDFormatType.CompressedFullData,
        zmx.ZRDFormatType.UncompressedFullData,
    ),
)
def test_run_nsc_trace_generate_default_zrd_read_all_process_segment_data(
    nsc_data_sys, remove_default_generated_zrd, zrd_format
):
    opsys = nsc_data_sys

    det = opsys.find(lambda obj: obj.is_detector)

    out = opsys.tools.run_nsc_ray_trace(ray_filter=f"H{det.number}", rayfile=zmx.ZRDFileOption(format_type=zrd_format))

    assert out.metadata.zrd_file.is_file()
    assert out.metadata.zrd_file == opsys.filepath.with_suffix(".ZRD")
    assert out.metadata.zrd_format == zrd_format

    if zmx.get_zos().version.epoch < 2024:
        with pytest.raises(RuntimeError, match="minimum.*version.*24.*required"):
            out.read_all_rays()
    else:
        rays = out.read_all_rays()

        assert rays

        # since we are filtering for rays hitting the detector, we expect all rays
        # from one source to be included, and the rest filtered out
        expect_num = _NUM_RAYS_PER_SOURCE

        assert rays.num_rays == expect_num
        assert rays.wavelengths.size == expect_num
        assert rays.num_segs_per_ray.size == expect_num

        segments = rays.data

        assert segments.num_segments == rays.num_segs_per_ray.sum()
        assert (
            segments[segments.hit_obj == det.number].size
            == segments[(segments.status & zmx.RayStatus.Terminated) != 0].size
        )
        assert not (
            (segments.status & zmx.RayStatus.TIR).astype(bool)
            | (segments.status & zmx.RayStatus.OrdinaryRay).astype(bool)
        ).any()

        assert_allclose(segments.intensity.m, segments.intensity.m[0], atol=1e-10)

        assert rays.indices_where(lambda d: d.hit_obj == det.number).size == expect_num


def test_run_nsc_trace_generate_default_zrd_use_explicit_rays(nsc_data_sys, remove_default_generated_zrd):
    opsys = nsc_data_sys

    out = opsys.tools.run_nsc_ray_trace(
        rayfile=True,
        explicit_rays=zmx.ExplicitNscRays(
            x0=0, y0=0, z0=0, l0=0, m0=0, n0=1, wavenumber=opsys.primary_wavelength.number, power=1.0
        ),
    )

    assert out.metadata.zrd_file.is_file()
    assert out.metadata.zrd_file == opsys.filepath.with_suffix(".ZRD")

    if zmx.get_zos().version.epoch < 2024:
        with pytest.raises(RuntimeError, match="minimum.*version.*24.*required"):
            out.read_all_rays()
    else:
        rays = out.read_all_rays()

        assert rays

        expect_num = 1

        assert rays.num_rays == expect_num
        assert rays.wavelengths.size == expect_num
        assert rays.num_segs_per_ray.size == expect_num

        segments = rays.data

        assert segments.num_segments == rays.num_segs_per_ray.sum()

        term_seg = segments[(segments.status & zmx.RayStatus.Terminated) != 0]
        assert term_seg.x.m == 0.0
        assert term_seg.y.m == 0.0


@pytest.mark.parametrize(
    "zrd_format",
    (
        zmx.ZRDFormatType.CompressedBasicData,
        zmx.ZRDFormatType.CompressedFullData,
        zmx.ZRDFormatType.UncompressedFullData,
    ),
)
def test_run_nsc_trace_generate_default_zrd_no_rays(nsc_data_sys, remove_default_generated_zrd, zrd_format, caplog):
    opsys = nsc_data_sys

    ver_maj = zmx.get_zos().version.epoch

    with opsys.temp_params():
        for source in opsys.filter_sources():
            source.num_analysis_rays = 0
        assert sum(source.num_analysis_rays.value for source in opsys.filter_sources()) == 0

        if ver_maj < 2024:
            with pytest.raises(RuntimeError, match="minimum.*version.*24.*required"):
                opsys.tools.run_nsc_ray_trace(rayfile=zmx.ZRDFileOption(format_type=zrd_format)).read_all_rays()
        else:
            with pytest.raises(RuntimeError, match="zero analysis rays"):
                opsys.tools.run_nsc_ray_trace(rayfile=zmx.ZRDFileOption(format_type=zrd_format)).read_all_rays()

    assert_count_log_level(caplog.records, "ERROR", expect_count=1)
    assert "zero analysis rays" in caplog.text

    for source in opsys.filter_sources():
        assert source.num_analysis_rays.value == _NUM_RAYS_PER_SOURCE


def test_run_nsc_trace_generate_default_zrd_no_sources(nsc_data_sys, remove_default_generated_zrd, caplog):
    opsys = nsc_data_sys

    ver_maj = zmx.get_zos().version.epoch

    with opsys.make_copy() as opsys_copy:
        for source in list(opsys_copy.filter_sources()):
            source_obj_type = source.obj_type
            removed_data = opsys_copy.remove(source)
            assert removed_data is not None
            assert removed_data.obj_type == source_obj_type

        if ver_maj < 2024:
            with pytest.raises(RuntimeError, match="minimum.*version.*24.*required"):
                opsys_copy.tools.run_nsc_ray_trace(rayfile=True).read_all_rays()
        else:
            with pytest.raises(RuntimeError, match="No sources defined"):
                opsys_copy.tools.run_nsc_ray_trace(rayfile=True).read_all_rays()

        assert_count_log_level(caplog.records, "ERROR", expect_count=1)
        assert "No sources defined" in caplog.text
