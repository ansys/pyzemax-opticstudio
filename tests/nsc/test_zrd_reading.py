"""Test NSC Ray Trace generating then reading ZRD file."""

import shutil

from numpy.testing import assert_allclose
import pytest

import ansys.zemax.opticstudio as zmx

from ..utils import assert_count_log_level


@pytest.fixture(scope="module")
def nsc_data_sys(zos_conn):
    zos_conn.load_sample("NSC_Data1.zmx")
    opsys_: zmx.typing.NscSystem = zos_conn.primary_system

    # Let's tune down the number of rays for testing, to keep things
    # running in reasonable time with not too much memory required
    source: zmx.typing.SourceEllipseObject = opsys_.find(lambda obj: obj.is_source)
    source.num_analysis_rays = 500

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
def test_run_nsc_trace_generate_default_zrd_read_all(
    nsc_data_sys, remove_default_generated_zrd, zrd_format
):
    opsys = nsc_data_sys

    out = opsys.tools.run_nsc_ray_trace_zrd(rayfile=zmx.ZRDFileOption(format_type=zrd_format))

    assert out.metadata.zrd_file.is_file()
    assert out.metadata.zrd_file == opsys.filepath.with_suffix(".ZRD")
    assert out.metadata.zrd_format == zrd_format

    if zmx.get_zos().metadata.zos_version.epoch < 24:
        with pytest.raises(RuntimeError, match="minimum.*version.*24.*required"):
            out.read_all_rays()
    else:
        rays = out.read_all_rays()

        assert rays

        source: zmx.typing.SourceEllipseObject = opsys.find(lambda obj: obj.is_source)
        expect_num = source.num_analysis_rays.value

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
    out = opsys.tools.run_nsc_ray_trace_zrd(rayfile=zmx.ZRDFileOption(name, format_type=zrd_format))

    assert out.metadata.zrd_file.is_file()
    assert out.metadata.zrd_file == opsys.filepath.with_name(name).with_suffix(".ZRD")
    assert out.metadata.zrd_format == zrd_format

    if zmx.get_zos().metadata.zos_version.epoch < 24:
        with pytest.raises(RuntimeError, match="minimum.*version.*24.*required"):
            out.read_all_rays()
    else:
        rays = out.read_all_rays()

        assert rays

        source: zmx.typing.SourceEllipseObject = opsys.find(lambda obj: obj.is_source)
        expect_num = source.num_analysis_rays.value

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
def test_run_nsc_trace_generate_default_zrd_read_in_ray_blocks(
    nsc_data_sys, remove_default_generated_zrd, zrd_format
):
    opsys = nsc_data_sys

    out = opsys.tools.run_nsc_ray_trace_zrd(rayfile=zmx.ZRDFileOption(format_type=zrd_format))

    assert out.metadata.zrd_file.is_file()
    assert out.metadata.zrd_file == opsys.filepath.with_suffix(".ZRD")
    assert out.metadata.zrd_format == zrd_format

    source: zmx.typing.SourceEllipseObject = opsys.find(lambda obj: obj.is_source)
    expect_num = source.num_analysis_rays.value

    blocks = 5
    rays_per_block = int(expect_num / blocks)
    if zmx.get_zos().metadata.zos_version.epoch < 24:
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

    out = opsys.tools.run_nsc_ray_trace_zrd(
        ray_filter=f"H{det.number}", rayfile=zmx.ZRDFileOption(format_type=zrd_format)
    )

    assert out.metadata.zrd_file.is_file()
    assert out.metadata.zrd_file == opsys.filepath.with_suffix(".ZRD")
    assert out.metadata.zrd_format == zrd_format

    if zmx.get_zos().metadata.zos_version.epoch < 24:
        with pytest.raises(RuntimeError, match="minimum.*version.*24.*required"):
            out.read_all_rays()
    else:
        rays = out.read_all_rays()

        assert rays

        source: zmx.typing.SourceEllipseObject = opsys.find(lambda obj: obj.is_source)
        expect_num = source.num_analysis_rays.value

        assert rays.num_rays == expect_num
        assert rays.wavelengths.size == expect_num
        assert rays.num_segs_per_ray.size == expect_num

        segments = rays.data

        assert segments.num_segments == rays.num_segs_per_ray.sum()
        assert (
            segments[segments.hit_obj == det.number].size
            == segments[segments.status == zmx.RayStatus.Terminated].size
        )
        assert not (
            (segments.status == zmx.RayStatus.TIR) | (segments.status == zmx.RayStatus.OrdinaryRay)
        ).any()

        assert_allclose(segments.intensity.m, segments.intensity.m[0], atol=1e-10)

        assert rays.indices_where(lambda d: d.hit_obj == det.number).size == expect_num


@pytest.mark.parametrize(
    "zrd_format",
    (
        zmx.ZRDFormatType.CompressedBasicData,
        zmx.ZRDFormatType.CompressedFullData,
        zmx.ZRDFormatType.UncompressedFullData,
    ),
)
def test_run_nsc_trace_generate_default_zrd_no_rays(
    nsc_data_sys, remove_default_generated_zrd, zrd_format, caplog
):
    opsys = nsc_data_sys
    source: zmx.typing.SourceEllipseObject = opsys.find(lambda obj: obj.is_source)

    ver_maj = zmx.get_zos().metadata.zos_version.epoch

    initial_rays = source.num_analysis_rays.value
    with source.num_analysis_rays.temp_value(0):
        assert source.num_analysis_rays.value == 0

        if ver_maj < 24:
            with pytest.raises(RuntimeError, match="minimum.*version.*24.*required"):
                opsys.tools.run_nsc_ray_trace_zrd(
                    rayfile=zmx.ZRDFileOption(format_type=zrd_format)
                ).read_all_rays()
        else:
            with pytest.raises(FileNotFoundError):
                opsys.tools.run_nsc_ray_trace_zrd(
                    rayfile=zmx.ZRDFileOption(format_type=zrd_format)
                ).read_all_rays()

    assert_count_log_level(caplog.records, "ERROR", expect_count=3)
    assert "zero analysis rays" in caplog.text
    assert "ZRD file was not written" in caplog.text
    if ver_maj >= 24:
        assert "Validation of setting 'zrd_file' failed"

    assert source.num_analysis_rays.value == initial_rays


def test_run_nsc_trace_generate_default_zrd_no_sources(
    nsc_data_sys, remove_default_generated_zrd, caplog
):
    opsys = nsc_data_sys

    ver_maj = zmx.get_zos().metadata.zos_version.epoch

    with opsys.make_copy() as opsys_copy:
        source = opsys_copy.find(lambda obj: obj.is_source)
        source_obj_type = source.obj_type
        removed_data = opsys_copy.remove(source)
        assert removed_data is not None
        assert removed_data.obj_type == source_obj_type

        if ver_maj < 24:
            with pytest.raises(RuntimeError, match="minimum.*version.*24.*required"):
                opsys_copy.tools.run_nsc_ray_trace_zrd().read_all_rays()
        else:
            with pytest.raises(FileNotFoundError):
                opsys_copy.tools.run_nsc_ray_trace_zrd().read_all_rays()

        assert_count_log_level(caplog.records, "ERROR", expect_count=3)
        assert "No sources defined" in caplog.text
        assert "ZRD file was not written" in caplog.text
        if ver_maj >= 24:
            assert "Validation of setting 'zrd_file' failed" in caplog.text
