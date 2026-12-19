# frozen_string_literal: true
require "json"
require "digest"
require_relative "runtime_events"

module Hisui
  # Turns checked zone data into runtime lookups without trusting any visual
  # candidate, embedded activation flag, or matching MapID on another build.
  # Entries are provided only by the independent, reviewed installation manifest.
  class NativeZoneBindings
    def initialize(port:, base_digest:, catalog:)
      raise ArgumentError, "invalid running base digest" unless digest?(base_digest)
      @port, @digest, @catalog = port, base_digest, catalog
    end

    # envelope = checked installation entries; read_blob and identity are
    # scoped host readers. They receive only IDs/keys already approved outside
    # this code. Never set an envelope by reading the art directory.
    def load(envelope, read_blob:, identity:)
      raise ArgumentError, "invalid approved grid list" unless envelope.is_a?(Array)
      result = {}
      envelope.each do |row|
        raise ArgumentError, "native zone review required" unless row.is_a?(Hash) &&
          row["approved"] == true && row["owner"] == REGION && row["base_digest"] == @digest
        id, key = row.values_at("map_id", "blob_key")
        ctx = @port.bind(id)
        raise ArgumentError, "unbound or duplicate MapID" unless ctx && !result.key?(id)
        raise ArgumentError, "invalid reviewed zone key" unless key.is_a?(String) &&
          key.match?(/\A[a-z0-9_-]+\z/) && digest?(row["blob_sha256"]) &&
          digest?(row["map_sha256"]) && digest?(row["report_sha256"])
        # Sharing a MapID is not enough: the active registry, native file
        # and independent zone review must identify the same map revision.
        raise ArgumentError, "native zone review differs from active map binding" unless
          ctx["map_sha256"] == row["map_sha256"]
        revision = row["map_sha256"].dup.freeze
        expected = row.values_at("blob_sha256", "report_sha256").map { |v| v.dup.freeze }.freeze
        key = key.dup.freeze
        current = identity.call(id)
        raise ArgumentError, "installed map differs from review" unless current.is_a?(Hash) &&
          current["base_digest"] == @digest && current["owner"] == REGION &&
          current["indexed"] == true && current["map_sha256"] == revision

        bytes = read_blob.call(key)
        raise ArgumentError, "zone blob differs from approval" unless bytes.is_a?(String) &&
          bytes.bytesize <= 8_000_000 && Digest::SHA256.hexdigest(bytes) == expected.first
        grid = JSON.parse(bytes)
        raise ArgumentError, "missing native zone provenance" unless grid.is_a?(Hash) &&
          grid["schema"] == "hisui-zone-grid-candidate-v1" && grid["activation"] == false &&
          grid["region"] == @catalog.region(ctx.fetch("map_region"))
        proof = grid["native_provenance"]
        size = grid["size"]
        unless proof.is_a?(Hash) && proof["map_id"] == id && proof["base_digest"] == @digest &&
               proof["map_sha256"] == revision && proof["report_sha256"] == expected.last &&
               size == current.values_at("width", "height") &&
               @port.bind(id)&.fetch("map_sha256", nil) == revision &&
               row.values_at("map_id", "blob_key", "map_sha256", "blob_sha256", "report_sha256") ==
                 [id, key, revision, *expected]
          raise ArgumentError, "not a reviewed native grid for this installation"
        end
        rows = grid.fetch("rows")
        result[id] = ZoneGrid.new(width: size[0], height: size[1], rows: rows, map_sha256: revision)
        rows.each_value do |spans|
          spans.each do |_, _, name, mode|
            next unless mode == "wild"
            pool = @catalog.encounter_table(ctx.fetch("map_region"), name, ctx.fetch("setting").to_s.to_sym)
            raise ArgumentError, "native grid names a missing or safe encounter pool" unless
              pool && pool["habitat"] != "safe" && !Array(pool["slots"]).empty?
          end
        end
      end
      result.freeze
    end

    private

    def digest?(value)
      value.is_a?(String) && value.match?(/\A[0-9a-f]{64}\z/)
    end
  end
end
