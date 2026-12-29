# Add only missing file API. Preserve installed native hexdigest implementation.
# If no digest provider exists, use reviewed Hoenn pure SHA, never recursive
# BlueMapIDKalosStartSeal.crypto (which may delegate back to Digest::SHA256).
unless defined?(Digest::SHA256) && Digest::SHA256.respond_to?(:file)
  module Digest
    class SHA256
      Result=Struct.new(:hexdigest) unless const_defined?(:Result,false)
      unless respond_to?(:hexdigest)
        def self.hexdigest(bytes)
          raise "reviewed native SHA unavailable" unless defined?(BlueMapIDHoennReleaseDigests) &&
            BlueMapIDHoennReleaseDigests.respond_to?(:self_test!) &&
            BlueMapIDHoennReleaseDigests.self_test!
          result=BlueMapIDHoennReleaseDigests.sha256(bytes.b)
          raise "invalid SHA-256" unless result.is_a?(String) && result.match?(/\A[0-9a-f]{64}\z/)
          result
        end
      end
      raise "actual SHA-256 vector mismatch" unless hexdigest("abc")=="ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
      def self.file(path)
        raise ArgumentError,"regular file required" unless File.file?(path) && !File.symlink?(path)
        hash=hexdigest(File.binread(path))
        raise "invalid SHA-256 result" unless hash.is_a?(String) && hash.match?(/\A[0-9a-f]{64}\z/)
        Result.new(hash)
      end
    end
  end
end
