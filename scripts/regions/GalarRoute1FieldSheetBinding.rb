# Only four author-attested scene sheet names; no fallback to an invisible actor.
require "digest"
module BlueGalarRoute1FieldSheetBinding
  SPECIES=[:SKWOVET,:ROOKIDEE,:WOOLOO,:NICKIT].freeze
  def self.bind(hashes:)
    return nil unless hashes.is_a?(Hash)&&hashes.keys.sort==SPECIES.sort&&
      hashes.values.all?{|v|v.is_a?(String)&&v.match?(/\A[a-f0-9]{64}\z/)}
    sealed=hashes.transform_values{|v|v.dup.freeze}.freeze
    proc do |actor|
      species=actor[:species] if actor.is_a?(Hash)
      next nil unless SPECIES.include?(species)
      key="BlueGalarR01Field_#{species}"
      rel="Graphics/Characters/#{key}"
      path=pbResolveBitmap(rel)
      next nil unless path==rel+".png"&&File.file?(path)&&
        Digest::SHA256.file(path).hexdigest==sealed.fetch(species)
      key
    end
  end
end
